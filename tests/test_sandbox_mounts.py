"""RLT-RV-005: sandbox mount handling, interpreter exposure and privilege drop.

Two kinds of tests, kept apart:

* Simulated (`TestMountinfo*`, `TestSecureSimulated`): the pure functions of
  `rlt_rv.compare.nsinit` driven by recorded or synthetic mountinfo tables and a
  fake kernel that enforces the kernel's flag locking. No namespace is created.
  They run everywhere.
* Actual Linux namespaces (`TestRealMounts`, `TestInterpreterExposure`,
  `TestHostWritePrevention`): real mounts made inside an outer user+mount
  namespace, inherited by the sandbox's nested namespaces (where the kernel locks
  them exactly as it locks the host's Snap mounts), and real interpreters and
  virtual environments under /tmp and under the home directory. Skipped, with
  the reason, where the sandbox cannot be established.

RLT_RV_EXTRA_PYTHONS (colon-separated interpreter paths) adds interpreters to the
interpreter-exposure tests, e.g. a CPython installed under the home directory.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

from rlt_rv.compare import nsinit as N
from rlt_rv.compare import sandbox

SRC = Path(sandbox.__file__).resolve().parents[2]

# Recorded on the RLT-OXI-001 VPS (Ubuntu 22.04.5): one of its 12 Snap SquashFS mounts, and its root.
VPS_SNAP = b"44 29 7:1 / /snap/core20/2922 ro,nodev,relatime shared:22 - squashfs /dev/loop1 ro,errors=continue,threads=single"
VPS_ROOT = b"29 1 252:1 / / rw,relatime shared:1 - ext4 /dev/vda1 rw"


def table(*lines: bytes) -> bytes:
    return b"\n".join(lines) + b"\n"


def snap_table(n: int = 12) -> bytes:
    rows = [VPS_ROOT]
    for i in range(n):
        rows.append(f"{44 + i} 29 7:{i + 1} / /snap/core20/{2900 + i} ro,nodev,relatime shared:{22 + i} - "
                    f"squashfs /dev/loop{i + 1} ro,errors=continue,threads=single".encode())
    return table(*rows)


class FakeKernel:
    """A mount table with the kernel's rule for mounts inherited into a user namespace:
    a remount that would clear nosuid, nodev, noexec or change the atime mode fails with EPERM."""

    LOCKED = {b"nosuid": N.MS_NOSUID, b"nodev": N.MS_NODEV, b"noexec": N.MS_NOEXEC}

    def __init__(self, data: bytes, where: dict | None = None, refuse=(), ignore=()):
        self.mounts = N.parse_mountinfo(data)
        self.where = where or {}
        self.refuse, self.ignore = set(refuse), set(ignore)
        self.calls = []

    def read(self):
        return [N.Mount(m.mount_id, m.parent_id, m.mount_point, list(m.options), m.fstype, m.source,
                        m.super_options) for m in self.mounts]

    def locate(self, m):
        return self.where.get(m.mount_id, N.VISIBLE)

    def remount(self, m, flags):
        self.calls.append((m.mount_point, flags))
        if m.mount_point in self.refuse:
            raise N.SetupError(f"cannot make {m.label()} read-only: Operation not permitted (errno 1)")
        cur = next(x for x in self.mounts if x.mount_id == m.mount_id)
        for opt, bit in self.LOCKED.items():
            if opt in cur.options and not flags & bit:
                raise N.SetupError(f"cannot make {m.label()} read-only: Operation not permitted (errno 1)")
        atime = b"noatime" if b"noatime" in cur.options else b"relatime" if b"relatime" in cur.options else b""
        want = (b"noatime" if flags & N.MS_NOATIME else b"" if flags & N.MS_STRICTATIME else b"relatime")
        if atime != want:
            raise N.SetupError(f"cannot make {m.label()} read-only: Operation not permitted (errno 1)")
        if m.mount_point in self.ignore:  # remount "succeeds" but changes nothing
            return
        cur.options = [b"ro" if o == b"rw" else o for o in cur.options]

    def secure(self, **kw):
        return N.secure(self.read, self.locate, self.remount, **kw)


class TestMountinfoParsing(unittest.TestCase):
    def test_vps_snap_record(self):
        (m,) = N.parse_mountinfo(table(VPS_SNAP))
        self.assertEqual((m.mount_id, m.parent_id, m.mount_point), (44, 29, b"/snap/core20/2922"))
        self.assertEqual(m.options, [b"ro", b"nodev", b"relatime"])
        self.assertEqual((m.fstype, m.source), (b"squashfs", b"/dev/loop1"))
        self.assertEqual(m.super_options, [b"ro", b"errors=continue", b"threads=single"])
        self.assertTrue(m.read_only)

    def test_escaped_paths_are_decoded(self):
        (m,) = N.parse_mountinfo(table(b"50 29 0:40 / /srv/a\\040b\\134c\\011d\\012e rw,nosuid - tmpfs x rw"))
        self.assertEqual(m.mount_point, b"/srv/a b\\c\td\ne")
        (m,) = N.parse_mountinfo(table(b"51 29 0:41 / /srv/caf\xc3\xa9 rw - tmpfs t\\040s rw"))
        self.assertEqual((m.mount_point, m.source), ("/srv/café".encode(), b"t s"))

    def test_several_optional_fields(self):
        (m,) = N.parse_mountinfo(table(b"60 29 0:5 / /x rw shared:3 master:1 propagate_from:1 unbindable - tmpfs t rw"))
        self.assertEqual(m.fstype, b"tmpfs")

    def test_ambiguous_records_fail_closed(self):
        bad = [
            b"44 29 7:1 / /snap/a\\04b ro - squashfs s ro",         # short escape
            b"44 29 7:1 / /snap/a\\x41 ro - squashfs s ro",         # non-octal escape
            b"44 29 7:1 / /snap/a\\777 ro - squashfs s ro",         # escape beyond one byte
            b"44 29 7:1 / /snap/a\\ ro - squashfs s ro",            # bare backslash
            b"44 29 7:1 / /snap/a ro squashfs s ro",                # no separator
            b"44 29 7:1 / /snap/a ro - squashfs s",                 # field missing after separator
            b"44 29 7:1 / /snap/a ro - squashfs s ro extra",        # extra field after separator
            b"44 29 7:1 / /snap/a  ro - squashfs s ro",             # empty field (double space)
            b"4x 29 7:1 / /snap/a ro - squashfs s ro",              # non-numeric ID
            b"44 29 7:1 / snap/a ro - squashfs s ro",               # relative mount point
            b"44 29 7:1 / /snap/a ro,rw - squashfs s ro",           # both access modes
            b"44 29 7:1 / /snap/a nodev - squashfs s ro",           # no access mode
        ]
        for line in bad:
            with self.subTest(line=line), self.assertRaises(N.AmbiguousMountinfo):
                N.parse_mountinfo(table(line))
        with self.assertRaises(N.AmbiguousMountinfo):  # duplicate mount ID
            N.parse_mountinfo(table(VPS_ROOT, b"29 1 7:1 / /x ro - squashfs s ro"))
        with self.assertRaises(N.AmbiguousMountinfo):
            N.parse_mountinfo(b"")
        with self.assertRaises(N.AmbiguousMountinfo):  # blank line inside the table
            N.parse_mountinfo(VPS_ROOT + b"\n\n" + VPS_SNAP + b"\n")


class TestMountinfoFlags(unittest.TestCase):
    def test_locked_flags_are_carried(self):
        (m,) = N.parse_mountinfo(table(b"70 29 0:9 / /w rw,nosuid,nodev,noexec,relatime - tmpfs t rw"))
        f = N.readonly_remount_flags(m)
        for bit in (N.MS_REMOUNT, N.MS_BIND, N.MS_RDONLY, N.MS_NOSUID, N.MS_NODEV, N.MS_NOEXEC, N.MS_RELATIME):
            self.assertTrue(f & bit, hex(bit))
        self.assertFalse(f & (N.MS_NOATIME | N.MS_STRICTATIME))

    def test_atime_modes(self):
        rows = N.parse_mountinfo(table(b"71 29 0:9 / /a rw,noatime,nodiratime - t t rw",
                                       b"72 29 0:9 / /b rw - t t rw", b"73 29 0:9 / /c rw,nosymfollow,idmapped - t t rw"))
        a, b, c = (N.readonly_remount_flags(m) for m in rows)
        self.assertTrue(a & N.MS_NOATIME and a & N.MS_NODIRATIME and not a & N.MS_STRICTATIME)
        self.assertTrue(b & N.MS_STRICTATIME)
        self.assertTrue(c & N.MS_NOSYMFOLLOW)

    def test_unknown_option_on_writable_mount_is_ambiguous(self):
        (m,) = N.parse_mountinfo(table(b"74 29 0:9 / /u rw,futureflag - t t rw"))
        with self.assertRaises(N.AmbiguousMountinfo):
            N.readonly_remount_flags(m)
        k = FakeKernel(table(b"74 29 0:9 / /u rw,futureflag - t t rw"))
        with self.assertRaises(N.AmbiguousMountinfo):
            k.secure()
        self.assertEqual(k.calls, [])

    def test_per_mount_options_not_superblock_options_decide(self):
        rows = N.parse_mountinfo(table(b"75 29 0:9 / /sb-ro rw,nodev - ext4 d ro",
                                       b"76 29 0:9 / /mnt-ro ro,nodev - ext4 d rw"))
        self.assertFalse(rows[0].read_only)  # writable mount of a read-only filesystem: still remounted
        self.assertTrue(rows[1].read_only)   # read-only mount of a writable filesystem: already read-only
        k = FakeKernel(table(*(b"75 29 0:9 / /sb-ro rw,nodev - ext4 d ro", b"76 29 0:9 / /mnt-ro ro,nodev - ext4 d rw")))
        k.secure()
        self.assertEqual([p for p, _ in k.calls], [b"/sb-ro"])


class TestSecureSimulated(unittest.TestCase):
    def test_already_read_only_snap_mounts_are_preserved(self):
        k = FakeKernel(snap_table())
        s = k.secure()
        self.assertEqual([p for p, _ in k.calls], [b"/"])  # only the writable root is remounted
        self.assertEqual((s["already_read_only"], s["remounted"]), (12, 1))

    def test_rv004_remount_of_snap_mount_is_refused_by_the_locked_flags(self):
        # The RLT-RV-004 remount (ro only) against the kernel's lock rule: the VPS failure, reproduced.
        k = FakeKernel(table(VPS_SNAP))
        m = k.read()[0]
        with self.assertRaisesRegex(N.SetupError, "cannot make /snap/core20/2922 read-only"):
            k.remount(m, N.MS_REMOUNT | N.MS_BIND | N.MS_RDONLY)
        k.remount(m, N.readonly_remount_flags(m))  # with the carried flags it is accepted

    def test_writable_mount_is_secured(self):
        k = FakeKernel(table(VPS_ROOT, b"80 29 0:50 / /data rw,nosuid,nodev,noexec,noatime shared:9 - xfs /dev/sdb rw"))
        s = k.secure()
        self.assertEqual(s["remounted"], 2)
        self.assertTrue(all(m.read_only for m in k.mounts))

    def test_writable_mount_that_cannot_be_secured_fails_closed(self):
        k = FakeKernel(table(VPS_ROOT, b"80 29 0:50 / /data rw,nosuid - xfs /dev/sdb rw"), refuse={b"/data"})
        with self.assertRaisesRegex(N.SetupError, "cannot make /data read-only"):
            k.secure()

    def test_remount_that_changes_nothing_is_caught_by_verification(self):
        k = FakeKernel(table(VPS_ROOT, b"80 29 0:50 / /data rw,nosuid - xfs /dev/sdb rw"), ignore={b"/data"})
        with self.assertRaisesRegex(N.SetupError, "still writable after securing: /data"):
            k.secure()
        k = FakeKernel(table(VPS_ROOT, b"80 29 0:50 / /data rw,nosuid - xfs /dev/sdb rw"))
        with self.assertRaisesRegex(N.SetupError, "still writable after securing: /data"):
            k.secure(skip={b"/data"})

    def test_nested_and_escaped_mounts(self):
        k = FakeKernel(table(VPS_ROOT,
                             b"81 29 0:51 / /srv/a\\040b rw,nodev - tmpfs t rw",
                             b"82 81 0:52 / /srv/a\\040b/inner rw,nosuid - tmpfs t rw"))
        k.secure()
        self.assertEqual([p for p, _ in k.calls], [b"/", b"/srv/a b", b"/srv/a b/inner"])
        self.assertTrue(all(m.read_only for m in k.mounts))

    def test_shadowed_and_unreachable_mounts_are_left_alone(self):
        k = FakeKernel(table(VPS_ROOT,
                             b"83 29 0:53 / /srv/s rw - tmpfs t rw",         # covered by 85
                             b"84 83 0:54 / /srv/s/under rw - tmpfs t rw",   # under a covered mount
                             b"85 83 0:55 / /srv/s rw - tmpfs t rw",         # the mount reached at /srv/s
                             b"86 29 0:56 / /root/private rw - tmpfs t rw"),  # cannot be looked up
                       where={83: N.SHADOWED, 84: N.SHADOWED, 86: N.UNREACHABLE_PATH})
        s = k.secure()
        self.assertEqual([p for p, _ in k.calls], [b"/", b"/srv/s"])
        self.assertEqual((s["shadowed"], s["unreachable"]), (2, 1))

    def test_shadowed_status_is_rechecked_in_verification(self):
        # a mount believed shadowed during securing but reachable at verification is refused
        k = FakeKernel(table(VPS_ROOT, b"83 29 0:53 / /srv/s rw - tmpfs t rw"))
        states = iter([N.SHADOWED])
        k.locate = lambda m: next(states, N.VISIBLE) if m.mount_id == 83 else N.VISIBLE
        with self.assertRaisesRegex(N.SetupError, "/srv/s"):
            k.secure()

    def test_own_scratch_mounts_are_exempt_only_by_id(self):
        rows = table(VPS_ROOT, b"90 29 0:60 / /tmp rw,nosuid,nodev - tmpfs rvtmp rw",
                     b"91 29 0:61 / /mnt/rv/work rw - ext4 /dev/vda1 rw")
        k = FakeKernel(rows)
        k.secure(own=frozenset({90}))
        self.assertEqual([p for p, _ in k.calls], [b"/", b"/mnt/rv/work"])
        self.assertIn(b"rw", k.mounts[1].options)
        with self.assertRaises(N.SetupError):  # a writable mount that is not the sandbox's own is refused
            N.verify(FakeKernel(rows).read(), lambda m: N.VISIBLE, own=frozenset({90}))


# ---------------------------------------------------------------------------------------------
# Actual Linux namespaces.

def _isolation() -> str | None:
    try:
        sandbox.probe()
        return None
    except sandbox.IsolationUnavailable as exc:
        return str(exc)


ISO = _isolation()


def _base_dir() -> str | None:
    """A host directory to cover with a test tmpfs inside the outer namespace (not hidden, no interpreter)."""
    avoid = [sandbox.interpreter(), os.path.realpath(sys.base_prefix), str(SRC)]
    for d in ("/srv", "/media", "/opt"):
        if os.path.isdir(d) and not os.path.islink(d) and not any(a == d or a.startswith(d + "/") for a in avoid):
            return d
    return None


OUTER = r'''
import ctypes, json, os, sys, tempfile
from pathlib import Path
from rlt_rv.compare import nsinit as N, sandbox
libc = ctypes.CDLL(None, use_errno=True)
libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_ulong, ctypes.c_char_p]
def mnt(src, tgt, fs, flags, data=None):
    e = lambda x: None if x is None else os.fsencode(x)
    if libc.mount(e(src), e(tgt), e(fs), flags, e(data)) != 0:
        raise OSError(ctypes.get_errno(), "outer mount " + tgt)
base, mode = sys.argv[1], sys.argv[2]
NS = N.MS_NOSUID | N.MS_NODEV
P = {"squash": base + "/squash", "rw": base + "/rw", "escaped": base + "/a b\\c\tt",
     "nested": base + "/n", "nested_inner": base + "/n/inner", "shadow_top": base + "/s"}
mnt("rvtbase", base, "tmpfs", NS, "mode=0755")
os.mkdir(P["squash"]); mnt("rvtsq", P["squash"], "tmpfs", NS, "mode=0755")
Path(P["squash"], "image").write_text("payload")
# read-only superblock and mount with locked nodev/nosuid: the SquashFS (Snap) shape
mnt(None, P["squash"], None, N.MS_REMOUNT | N.MS_RDONLY | NS)
os.mkdir(P["rw"]); mnt("rvtrw", P["rw"], "tmpfs", NS | N.MS_NOEXEC | N.MS_NOATIME, "mode=0777")
os.mkdir(P["escaped"]); mnt("rvt esc", P["escaped"], "tmpfs", NS, "mode=0777")
os.mkdir(P["nested"]); mnt("rvtn", P["nested"], "tmpfs", NS, "mode=0777")
os.mkdir(P["nested_inner"]); mnt("rvtni", P["nested_inner"], "tmpfs", N.MS_NOSUID, "mode=0777")
os.mkdir(P["shadow_top"]); mnt("rvts1", P["shadow_top"], "tmpfs", NS, "mode=0777")
os.mkdir(P["shadow_top"] + "/under"); mnt("rvtsu", P["shadow_top"] + "/under", "tmpfs", NS, "mode=0777")
mnt("rvts2", P["shadow_top"], "tmpfs", NS, "mode=0777")
out = {"paths": P}
if mode == "kernel":
    # The RV-004 remount (ro only) and the RV-005 remount (ro + carried flags) of the SquashFS-shaped
    # mount, in a nested user namespace where the kernel has locked its flags.
    code = ("import ctypes,os,sys;l=ctypes.CDLL(None,use_errno=True);p=sys.argv[1].encode();"
            "r1=l.mount(None,p,None,%d,None);e1=ctypes.get_errno();r2=l.mount(None,p,None,%d,None);"
            "print(r1,os.strerror(e1) if r1 else 'ok',r2)" % (N.MS_REMOUNT | N.MS_BIND | N.MS_RDONLY,
             N.MS_REMOUNT | N.MS_BIND | N.MS_RDONLY | NS | N.MS_RELATIME))
    r = __import__("subprocess").run(["unshare", "--user", "--map-root-user", "--mount", "--propagation", "private",
                                       sys.executable, "-I", "-c", code, P["squash"]], capture_output=True, text=True)
    out["kernel"] = r.stdout.split() if r.returncode == 0 else ["error", r.stderr]
    print(json.dumps(out)); sys.exit(0)
subject = (
    "import json, os\n"
    "P = json.load(open('paths.json'))\n"
    "res = {}\n"
    "for k, p in P.items():\n"
    "    try:\n"
    "        open(os.path.join(p, '.w'), 'w'); res[k] = 'WRITABLE'\n"
    "    except OSError as e:\n"
    "        res[k] = e.errno\n"
    "res['under_visible'] = os.path.exists(P['shadow_top'] + '/under')\n"
    "res['squash_readable'] = open(P['squash'] + '/image').read()\n"
    "res['mountinfo'] = open('/proc/self/mountinfo', 'rb').read().decode('latin-1')\n"
    "print(json.dumps(res))\n")
with tempfile.TemporaryDirectory() as td:
    Path(td, "s.py").write_text(subject)
    Path(td, "paths.json").write_text(json.dumps(P))
    faults = {"strip": {"strip_locked_flags": True}, "skip": {"skip_remount": [P["rw"]]}}.get(mode)
    r = sandbox.run_isolated(Path(td), [sandbox.interpreter(), "-I", "-B", "s.py"], timeout=30, memory_mb=512,
                             max_output=1 << 20, _faults=faults)
out.update(rc=r.returncode, stdout=r.stdout.decode("utf-8", "replace"), stderr=r.stderr.decode("utf-8", "replace"))
print(json.dumps(out))
'''


@unittest.skipIf(ISO is not None, f"isolation unavailable: {ISO}")
class TestRealMounts(unittest.TestCase):
    """Actual namespace execution: mounts created in an outer user namespace are inherited, and locked,
    exactly like host mounts. tmpfs stands in for SquashFS (unprivileged namespaces cannot mount
    SquashFS); the per-mount flags and the kernel's locking are the same."""

    @classmethod
    def setUpClass(cls):
        cls.base = _base_dir()
        if cls.base is None:
            raise unittest.SkipTest("no host directory (/srv, /media, /opt) to cover in the outer namespace")

    def outer(self, mode: str) -> dict:
        env = dict(os.environ, PYTHONPATH=str(SRC))
        r = subprocess.run(["unshare", "--user", "--map-root-user", "--mount", "--propagation", "private",
                            sys.executable, "-c", OUTER, self.base, mode], capture_output=True, text=True, env=env,
                           timeout=120)
        if r.returncode != 0:
            self.skipTest(f"outer namespace unavailable: {r.stderr.strip()[-300:]}")
        return json.loads(r.stdout)

    def test_kernel_refuses_rv004_remount_of_locked_read_only_mount(self):
        out = self.outer("kernel")
        self.assertEqual(out["kernel"][:3], ["-1", "Operation", "not"], out)  # EPERM, as on the VPS
        self.assertEqual(out["kernel"][-1], "0", out)                         # flags carried: accepted

    def test_mounts_are_secured_and_proved(self):
        out = self.outer("run")
        self.assertEqual(out["rc"], 0, out["stderr"])
        res = json.loads(out["stdout"])
        for k in ("squash", "rw", "escaped", "nested", "nested_inner", "shadow_top"):
            self.assertEqual(res[k], 30, f"{k}: expected EROFS, got {res[k]}")  # EROFS
        self.assertFalse(res["under_visible"])
        self.assertEqual(res["squash_readable"], "payload")
        info = {m.mount_point: m for m in N.parse_mountinfo(res["mountinfo"].encode("latin-1"))}
        P = out["paths"]
        sq = info[os.fsencode(P["squash"])].options
        self.assertTrue({b"ro", b"nosuid", b"nodev"} <= set(sq), sq)
        rw = info[os.fsencode(P["rw"])].options
        self.assertTrue({b"ro", b"nosuid", b"nodev", b"noexec", b"noatime"} <= set(rw), rw)
        self.assertIn(b"ro", info[os.fsencode(P["escaped"])].options)
        self.assertIn(b"ro", info[os.fsencode(P["nested_inner"])].options)

    def test_negative_control_remount_without_locked_flags_is_refused(self):
        out = self.outer("strip")
        self.assertEqual(out["rc"], N.EXIT_SETUP, out)
        self.assertRegex(out["stderr"], r"rv-sandbox: cannot make .* read-only: Operation not permitted")
        self.assertEqual(out["stdout"], "")

    def test_negative_control_writable_mount_left_behind_is_refused(self):
        out = self.outer("skip")
        self.assertEqual(out["rc"], N.EXIT_SETUP, out)
        self.assertIn("still writable after securing: " + out["paths"]["rw"], out["stderr"])
        self.assertEqual(out["stdout"], "")


@unittest.skipIf(ISO is not None, f"isolation unavailable: {ISO}")
class TestHostWritePrevention(unittest.TestCase):
    """The subject is uid 0 of its namespace: it must hold no capability to undo the mount layout."""

    def test_subject_cannot_unmount_remount_or_write_host(self):
        marker_dir = Path(tempfile.mkdtemp(prefix="rv005-host-", dir=os.path.expanduser("~")
                                           if os.access(os.path.expanduser("~"), os.W_OK) else None))
        try:
            marker_dir.chmod(0o777)
            with tempfile.TemporaryDirectory() as td:
                Path(td, "p.py").write_text(
                    "import ctypes, json, os, sys\n"
                    "l = ctypes.CDLL(None, use_errno=True)\n"
                    "r = {}\n"
                    "for p in ('/home', '/root', '/tmp', '/proc', '/mnt/rv/work'):\n"
                    "    r['umount ' + p] = l.umount2(p.encode(), 2)\n"
                    "for p in ('/', '/usr', '/mnt/rv/work'):\n"
                    "    r['remount rw ' + p] = l.mount(None, p.encode(), None, 0x20 | 0x1000, None)\n"
                    "r['new tmpfs'] = l.mount(b'x', b'/mnt', b'tmpfs', 0, None)\n"
                    "try:\n    open(sys.argv[1] + '/marker', 'w'); r['host write'] = 0\n"
                    "except OSError:\n    r['host write'] = -1\n"
                    "st = dict(x.split(':', 1) for x in open('/proc/self/status') if ':' in x)\n"
                    "r['caps'] = [st[c].strip() for c in ('CapInh', 'CapPrm', 'CapEff', 'CapBnd', 'CapAmb')]\n"
                    "r['nnp'] = st['NoNewPrivs'].strip()\n"
                    "print(json.dumps(r))\n")
                res = sandbox.run_isolated(Path(td), [sandbox.interpreter(), "-I", "p.py", str(marker_dir)],
                                           timeout=20, memory_mb=512, max_output=65536)
            r = json.loads(res.stdout)
            for k, v in r.items():
                if k.startswith(("umount", "remount", "new", "host")):
                    self.assertEqual(v, -1, k)
            self.assertEqual(r["caps"], ["0000000000000000"] * 5)
            self.assertEqual(r["nnp"], "1")
            self.assertEqual(list(marker_dir.iterdir()), [])
        finally:
            shutil.rmtree(marker_dir, ignore_errors=True)


SUBJECT_VIEW = (
    "import json, os, sys\n"
    "def walk(d):\n"
    "    out = []\n"
    "    for e in sorted(os.listdir(d)):\n"
    "        p = os.path.join(d, e)\n"
    "        out.append(p)\n"
    "        if os.path.isdir(p) and not os.path.islink(p) and p not in KEEP: out += walk(p)\n"
    "    return out\n"
    "KEEP = set(json.load(open('keep.json')))\n"
    "seen = {h: walk(h) for h in ('/home', '/root', '/var/tmp') if os.path.isdir(h)}\n"
    "w = []\n"
    "for k in KEEP:\n"
    "    try:\n"
    "        open(os.path.join(k, '.w') if os.path.isdir(k) else k, 'a'); w.append(k)\n"
    "    except OSError: pass\n"
    "print(json.dumps({'seen': seen, 'writable': w, 'exe': sys.executable, 'version': sys.version}))\n")

DRIVER = r'''
import json, os, sys, tempfile
sys.path.insert(0, sys.argv[1])
from pathlib import Path
from rlt_rv.compare import sandbox
out = {"probe": None}
try:
    out["probe"] = sandbox.probe()
except sandbox.IsolationUnavailable as exc:
    out["error"] = str(exc)
    print(json.dumps(out)); sys.exit(0)
keep = [k["path"] for k in sandbox.exposed_interpreter_files()]
with tempfile.TemporaryDirectory() as td:
    Path(td, "v.py").write_text(sys.argv[2]); Path(td, "keep.json").write_text(json.dumps(keep))
    r = sandbox.run_isolated(Path(td), [sandbox.interpreter(), "-I", "-B", "v.py"], timeout=30, memory_mb=512,
                             max_output=1 << 20)
out.update(keep=keep, interpreter=sandbox.interpreter(), rc=r.returncode, view=r.stdout.decode(), err=r.stderr.decode())
print(json.dumps(out))
'''


@unittest.skipIf(ISO is not None, f"isolation unavailable: {ISO}")
class TestInterpreterExposure(unittest.TestCase):
    """System Python and virtual environments under /tmp and under the home directory (actual namespaces)."""

    def drive(self, python: str) -> dict:
        r = subprocess.run([python, "-I", "-c", DRIVER, str(SRC), SUBJECT_VIEW], capture_output=True, text=True,
                           timeout=180)
        self.assertEqual(r.returncode, 0, r.stderr)
        out = json.loads(r.stdout)
        self.assertIsNone(out.get("error"), out.get("error"))
        self.assertEqual(out["rc"], 0, out["err"])
        return out

    def check_view(self, out: dict) -> None:
        view = json.loads(out["view"])
        keep = out["keep"]
        allowed = set(keep)
        for k in keep:
            while k not in ("/", ""):
                k = os.path.dirname(k)
                allowed.add(k)
        for h, entries in view["seen"].items():
            for p in entries:
                self.assertTrue(p in allowed or any(p.startswith(k + "/") for k in keep), f"{p} visible in {h}")
        self.assertEqual(view["writable"], [])
        self.assertEqual(out["probe"]["interpreter_exposure"], keep)

    def venv(self, parent: str, copies: bool) -> str:
        d = tempfile.mkdtemp(prefix="rv005-venv-", dir=parent)
        self.addCleanup(shutil.rmtree, d, True)
        args = [sandbox.interpreter(), "-m", "venv", "--without-pip"] + (["--copies"] if copies else []) + [d]
        r = subprocess.run(args, capture_output=True, text=True, timeout=180)
        if r.returncode != 0:
            self.skipTest(f"cannot create a virtual environment: {r.stderr.strip()[-200:]}")
        return os.path.join(d, "bin", "python")

    def homes(self) -> list[str]:
        out = []
        for d in (os.path.expanduser("~"), "/home"):
            d = os.path.realpath(d)
            if sandbox._hidden(d) and os.path.isdir(d) and os.access(d, os.W_OK) and d not in out:
                out.append(d)
        return out

    def test_system_python(self):
        out = self.drive(sandbox.interpreter())
        self.check_view(out)
        self.assertEqual(out["interpreter"], sandbox.interpreter())

    def test_virtual_environments_under_tmp(self):
        for copies in (False, True):
            with self.subTest(copies=copies):
                out = self.drive(self.venv("/tmp", copies))
                self.check_view(out)
                if copies:  # the copied executable lives under /tmp: it and pyvenv.cfg are bound back, nothing else
                    venv_dir = os.path.dirname(os.path.dirname(out["interpreter"]))
                    self.assertEqual([k for k in out["keep"] if k.startswith("/tmp/")],
                                     [out["interpreter"], os.path.join(venv_dir, "pyvenv.cfg")])
                else:       # a symlinked environment runs its base interpreter: nothing of the venv is exposed
                    self.assertFalse(any(k.startswith("/tmp/") for k in out["keep"]))

    def test_virtual_environments_under_home(self):
        homes = self.homes()
        if not homes:
            self.skipTest("no writable directory under /home or /root")
        for h in homes:
            for copies in (False, True):
                with self.subTest(home=h, copies=copies):
                    py = self.venv(h, copies)
                    out = self.drive(py)
                    self.check_view(out)
                    venv_dir = os.path.dirname(os.path.dirname(py))
                    exposed_from_venv = [k for k in out["keep"] if k.startswith(venv_dir + "/")]
                    self.assertEqual(exposed_from_venv,
                                     [out["interpreter"], os.path.join(venv_dir, "pyvenv.cfg")] if copies else [])

    def test_extra_interpreters(self):
        extra = [p for p in os.environ.get("RLT_RV_EXTRA_PYTHONS", "").split(":") if p]
        if not extra:
            self.skipTest("RLT_RV_EXTRA_PYTHONS not set")
        for py in extra:
            with self.subTest(python=py):
                out = self.drive(py)
                self.check_view(out)
                for k in out["keep"]:
                    self.assertTrue(sandbox._hidden(k), k)


if __name__ == "__main__":
    unittest.main()
