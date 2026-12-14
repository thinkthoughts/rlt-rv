"""In-namespace initializer of the RLT-RV isolation sandbox (RLT-RV-005).

`sandbox.run_isolated` starts this file's source, with the sandbox's own
interpreter (`-I -S -B -c`), as the first process of the fresh user, PID,
network and mount namespaces. It establishes the mount layout with direct
mount(2) calls (the result no longer depends on the util-linux version), proves
the layout by mount ID, drops every capability and only then replaces itself
with the subject command. Any step that cannot be established or proved ends
the run with exit status 125 and a `rv-sandbox:` diagnostic: fail closed.

Mount handling:

* /proc/self/mountinfo is parsed as bytes. Mount points are octal-unescaped
  (`\\040` space, `\\011` tab, `\\012` newline, `\\134` backslash); a record
  that does not parse unambiguously (malformed escape, missing `-` separator,
  wrong field count, duplicate mount ID, relative path, both or neither of
  rw/ro) aborts the run.
* Read-only means the per-mount option `ro` (field 6). The superblock options
  after the `-` separator never decide anything: a writable mount of a
  read-only filesystem is still remounted read-only, and a read-only mount of a
  writable filesystem is already read-only.
* A record is acted on only when it is the mount actually reached through its
  path: the path is opened with O_PATH|O_NOFOLLOW and the mount ID of the open
  file (fdinfo `mnt_id`) must equal the record's ID. Mounts stacked under
  another mount, or under a mount on an ancestor directory, are unreachable by
  path and are left alone; a path the sandboxed user cannot look up at all is
  equally unreachable for the subject (same credentials, fewer capabilities).
* Mounts that are already read-only are kept as they are (in a less privileged
  user namespace the kernel locks them read-only). Writable mounts are
  remounted with MS_REMOUNT|MS_BIND|MS_RDONLY plus their current per-mount
  flags (nosuid, nodev, noexec, atime mode, nosymfollow). The kernel locks
  those flags for mounts inherited into a user namespace, so a remount that
  omitted them failed with EPERM (the RLT-RV-005 replay failure on Ubuntu
  22.04, util-linux 2.37). An unknown per-mount option on a writable mount is
  ambiguous and aborts the run.
* After each pass mountinfo is read again and every reachable mount must carry
  `ro`, except the sandbox's own writable mounts (/proc of the new PID
  namespace, the private /dev/shm and the /tmp scratch), identified by mount ID.
  The tmpfs mounts that hide host directories, and the skeleton directories
  leading to bound-back interpreter files, are read-only.

The subject cannot undo the layout: the capability bounding set, the ambient,
inheritable, permitted and effective sets are emptied and no_new_privs is set,
so the subject (uid 0 of the namespace) holds no capability after exec.

The pure functions (parsing, flag selection, `secure`, `verify`) take their
kernel access as arguments so that tests can drive them with simulated mount
tables; `main` binds them to the real kernel.
"""

import ctypes
import errno
import json
import os
import sys

MS_RDONLY = 0x1
MS_NOSUID = 0x2
MS_NODEV = 0x4
MS_NOEXEC = 0x8
MS_REMOUNT = 0x20
MS_NOSYMFOLLOW = 0x100
MS_NOATIME = 0x400
MS_NODIRATIME = 0x800
MS_BIND = 0x1000
MS_RELATIME = 0x200000
MS_STRICTATIME = 0x1000000
MNT_DETACH = 0x2

EXIT_SETUP = 125

# Per-mount options that are carried into a read-only remount.
CARRIED = {b"nosuid": MS_NOSUID, b"nodev": MS_NODEV, b"noexec": MS_NOEXEC, b"noatime": MS_NOATIME,
           b"nodiratime": MS_NODIRATIME, b"relatime": MS_RELATIME, b"nosymfollow": MS_NOSYMFOLLOW}
# Per-mount options that need nothing carried (the access mode is set explicitly; an idmapping stays).
NEUTRAL = {b"rw", b"ro", b"idmapped"}
# Lookup failures that make a mount point unreachable for the subject too.
UNREACHABLE = {errno.ENOENT, errno.EACCES, errno.EPERM, errno.ENOTDIR, errno.ELOOP, errno.ENAMETOOLONG}

VISIBLE, SHADOWED, UNREACHABLE_PATH = "visible", "shadowed", "unreachable"


class SetupError(Exception):
    """Isolation could not be established or proved."""


class AmbiguousMountinfo(SetupError):
    pass


class Mount:
    __slots__ = ("mount_id", "parent_id", "mount_point", "options", "fstype", "source", "super_options")

    def __init__(self, mount_id, parent_id, mount_point, options, fstype, source, super_options):
        self.mount_id, self.parent_id, self.mount_point = mount_id, parent_id, mount_point
        self.options, self.fstype, self.source, self.super_options = options, fstype, source, super_options

    @property
    def read_only(self):
        return b"ro" in self.options

    def label(self):
        return self.mount_point.decode("utf-8", "backslashreplace")

    def __repr__(self):
        return f"Mount({self.mount_id}, {self.mount_point!r}, {b','.join(self.options)!r})"


def unescape(field):
    """Decode the kernel's octal escapes; anything else after a backslash is ambiguous."""
    out = bytearray()
    i = 0
    while i < len(field):
        c = field[i]
        if c == 0x5C:
            digits = field[i + 1:i + 4]
            if len(digits) != 3 or any(d not in b"01234567" for d in digits) or int(digits, 8) > 0xFF:
                raise AmbiguousMountinfo(f"malformed escape in mountinfo field {field!r}")
            out.append(int(digits, 8))
            i += 4
        else:
            out.append(c)
            i += 1
    return bytes(out)


def parse_mountinfo(data):
    """Parse /proc/<pid>/mountinfo (bytes) into Mount records; raise AmbiguousMountinfo when unsure."""
    mounts, seen = [], set()
    lines = data.split(b"\n")
    if lines and lines[-1] == b"":
        lines.pop()
    if not lines:
        raise AmbiguousMountinfo("empty mountinfo")
    for line in lines:
        f = line.split(b" ")
        if any(x == b"" for x in f) or len(f) < 10:
            raise AmbiguousMountinfo(f"malformed mountinfo record {line!r}")
        try:
            sep = f.index(b"-", 6)
        except ValueError:
            raise AmbiguousMountinfo(f"mountinfo record without separator {line!r}") from None
        tail = f[sep + 1:]
        if len(tail) != 3:
            raise AmbiguousMountinfo(f"mountinfo record with {len(tail)} fields after the separator {line!r}")
        if not (f[0].isdigit() and f[1].isdigit()):
            raise AmbiguousMountinfo(f"mountinfo record with non-numeric IDs {line!r}")
        mid, pid = int(f[0]), int(f[1])
        if mid in seen:
            raise AmbiguousMountinfo(f"duplicate mount ID {mid}")
        seen.add(mid)
        path = unescape(f[4])
        if not path.startswith(b"/") or b"\0" in path:
            raise AmbiguousMountinfo(f"mount point is not an absolute path {f[4]!r}")
        opts = f[5].split(b",")
        if (b"ro" in opts) == (b"rw" in opts):
            raise AmbiguousMountinfo(f"per-mount options of {path!r} do not say rw or ro exactly once: {f[5]!r}")
        mounts.append(Mount(mid, pid, path, opts, unescape(tail[0]), unescape(tail[1]), tail[2].split(b",")))
    return mounts


def readonly_remount_flags(m):
    """mount(2) flags that make `m` read-only while keeping every (possibly kernel-locked) per-mount flag."""
    flags = MS_REMOUNT | MS_BIND | MS_RDONLY
    for o in m.options:
        if o in CARRIED:
            flags |= CARRIED[o]
        elif o not in NEUTRAL:
            raise AmbiguousMountinfo(f"{m.label()}: unknown per-mount option {o.decode('ascii', 'replace')!r}")
    if not flags & (MS_NOATIME | MS_RELATIME):
        flags |= MS_STRICTATIME
    return flags


def secure(read_mounts, locate, remount, own=frozenset(), skip=frozenset()):
    """Make every reachable mount read-only (except `own`) and prove it. Returns a summary.

    read_mounts() -> [Mount]; locate(Mount) -> VISIBLE | SHADOWED | UNREACHABLE_PATH;
    remount(Mount, flags) raises SetupError on failure. `skip` (mount points) exists only for
    negative controls: a remount that silently did not happen must be refused by the verification.
    """
    summary = {"already_read_only": 0, "remounted": 0, "shadowed": 0, "unreachable": 0, "own": 0}
    for m in read_mounts():
        where = locate(m)
        if where == SHADOWED:
            summary["shadowed"] += 1
        elif where == UNREACHABLE_PATH:
            summary["unreachable"] += 1
        elif m.mount_id in own:
            summary["own"] += 1
        elif m.read_only:
            summary["already_read_only"] += 1
        else:
            flags = readonly_remount_flags(m)
            if m.mount_point not in skip:
                remount(m, flags)
            summary["remounted"] += 1
    verify(read_mounts(), locate, own)
    return summary


def verify(mounts, locate, own=frozenset()):
    """Every mount reachable through its path is read-only, apart from the sandbox's own mounts."""
    bad = [m.label() for m in mounts if m.mount_id not in own and not m.read_only and locate(m) == VISIBLE]
    if bad:
        raise SetupError("mounts still writable after securing: " + ", ".join(bad))


# ---------------------------------------------------------------------------------------------
# Kernel bindings (only exercised inside the namespace).

class Kernel:
    def __init__(self):
        self.libc = ctypes.CDLL(None, use_errno=True)
        self.libc.mount.argtypes = [ctypes.c_char_p, ctypes.c_char_p, ctypes.c_char_p, ctypes.c_ulong,
                                    ctypes.c_char_p]
        self.libc.umount2.argtypes = [ctypes.c_char_p, ctypes.c_int]
        self.libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
        # Kept open across the replacement of /proc: it always shows this process's current mount table.
        self.proc = os.open("/proc/self", os.O_RDONLY | os.O_DIRECTORY | os.O_CLOEXEC)

    def _read(self, rel):
        fd = os.open(rel, os.O_RDONLY | os.O_CLOEXEC, dir_fd=self.proc)
        try:
            chunks = []
            while True:
                b = os.read(fd, 1 << 16)
                if not b:
                    return b"".join(chunks)
                chunks.append(b)
        finally:
            os.close(fd)

    def read_mounts(self):
        return parse_mountinfo(self._read("mountinfo"))

    def mount_id_of(self, path):
        """Mount ID reached through `path`, or None when the path cannot be looked up."""
        try:
            fd = os.open(path, os.O_PATH | os.O_NOFOLLOW | os.O_CLOEXEC)
        except OSError as exc:
            if exc.errno in UNREACHABLE:
                return None
            raise SetupError(f"cannot look up {path!r}: {exc}") from None
        try:
            for line in self._read(f"fdinfo/{fd}").splitlines():
                if line.startswith(b"mnt_id:"):
                    return int(line.split()[1])
        finally:
            os.close(fd)
        raise SetupError("fdinfo has no mnt_id (kernel too old to verify mounts)")

    def locate(self, m):
        got = self.mount_id_of(m.mount_point)
        if got is None:
            return UNREACHABLE_PATH
        return VISIBLE if got == m.mount_id else SHADOWED

    def _call(self, what, rc):
        if rc != 0:
            e = ctypes.get_errno()
            raise SetupError(f"{what}: {os.strerror(e)} (errno {e})")

    def remount(self, m, flags):
        self._call(f"cannot make {m.label()} read-only",
                   self.libc.mount(None, m.mount_point, None, flags, None))

    def mount(self, source, target, fstype, flags, data=None):
        self._call(f"cannot mount {fstype or 'bind'} on {target}",
                   self.libc.mount(_b(source), _b(target), _b(fstype), flags, _b(data)))
        mid = self.mount_id_of(target)
        if mid is None:
            raise SetupError(f"{target} is unreachable right after mounting it")
        return mid

    def umount(self, target):
        self._call(f"cannot detach {target}", self.libc.umount2(_b(target), MNT_DETACH))

    def drop_privileges(self):
        PR_CAPBSET_DROP, PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL, PR_SET_NO_NEW_PRIVS = 24, 47, 4, 38
        for cap in range(64):
            if self.libc.prctl(PR_CAPBSET_DROP, cap, 0, 0, 0) != 0:
                if ctypes.get_errno() == errno.EINVAL:
                    break  # past the kernel's last capability
                self._call(f"cannot drop capability {cap} from the bounding set", -1)
        if self.libc.prctl(PR_CAP_AMBIENT, PR_CAP_AMBIENT_CLEAR_ALL, 0, 0, 0) != 0 \
                and ctypes.get_errno() != errno.EINVAL:  # EINVAL: kernel without ambient capabilities
            self._call("cannot clear ambient capabilities", -1)

        class Header(ctypes.Structure):
            _fields_ = [("version", ctypes.c_uint32), ("pid", ctypes.c_int)]

        class Data(ctypes.Structure):
            _fields_ = [("effective", ctypes.c_uint32), ("permitted", ctypes.c_uint32),
                        ("inheritable", ctypes.c_uint32)]

        hdr, data = Header(0x20080522, 0), (Data * 2)()
        self._call("cannot clear capability sets", self.libc.capset(ctypes.byref(hdr), data))
        self._call("cannot set no_new_privs", self.libc.prctl(PR_SET_NO_NEW_PRIVS, 1, 0, 0, 0))
        status = {}
        for line in self._read("status").splitlines():
            k, _, v = line.partition(b":")
            status[k] = v.strip()
        for k in (b"CapInh", b"CapPrm", b"CapEff", b"CapBnd", b"CapAmb"):
            if k in status and int(status[k], 16) != 0:
                raise SetupError(f"capabilities remain after dropping them ({k.decode()} {status[k].decode()})")
        if status.get(b"NoNewPrivs", b"1") != b"1":
            raise SetupError("no_new_privs is not set")


def _b(x):
    return None if x is None else (x if isinstance(x, bytes) else os.fsencode(x))


def _create(path, kind):
    """Create a mount target (and its ancestors) inside a sandbox tmpfs."""
    os.makedirs(os.path.dirname(path) or "/", mode=0o755, exist_ok=True)
    if kind == "dir":
        os.makedirs(path, mode=0o755, exist_ok=True)
    elif not os.path.lexists(path):
        os.close(os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_CLOEXEC, 0o444))


def establish(k, cfg):
    """The whole layout; returns the scratch mounts' IDs. Raises SetupError."""
    faults = cfg.get("faults", {})
    skip = frozenset(_b(p) for p in faults.get("skip_remount", []))
    remount = k.remount
    if faults.get("strip_locked_flags"):
        # Negative control: the pre-RLT-RV-005 remount, which drops kernel-locked flags.
        remount = lambda m, flags: k.remount(m, MS_REMOUNT | MS_BIND | MS_RDONLY)  # noqa: E731

    # 1. every inherited mount reachable by path becomes read-only (proved by mount ID)
    secure(k.read_mounts, k.locate, remount, skip=skip)

    own = set()
    # 2. a procfs of the new PID namespace (an empty read-only tmpfs where procfs cannot be mounted)
    try:
        own.add(k.mount("rvproc", "/proc", "proc", MS_NOSUID | MS_NODEV | MS_NOEXEC))
    except SetupError:
        k.mount("rvnoproc", "/proc", "tmpfs", MS_RDONLY | MS_NOSUID | MS_NODEV | MS_NOEXEC, "mode=0555")
    if os.path.isdir("/dev/shm"):
        own.add(k.mount("rvshm", "/dev/shm", "tmpfs", MS_NOSUID | MS_NODEV, "mode=1777,size=16m"))

    # 3. the run directory and staged copies of the interpreter files that live in hidden directories
    # (not an own scratch mount: the final pass makes it read-only like everything else)
    k.mount("rvroot", "/mnt", "tmpfs", MS_NOSUID | MS_NODEV, "mode=0755")
    work = cfg["work_mount"]
    _create(work, "dir")
    k.mount(cfg["workdir"], work, None, MS_BIND)
    staged = []
    for i, item in enumerate(cfg["keep"]):
        st = f"/mnt/rv/keep/{i}"
        _create(st, item["kind"])
        k.mount(item["path"], st, None, MS_BIND)
        staged.append(st)

    # 4. hidden host directories: empty private tmpfs; /tmp becomes the only writable scratch
    for h in cfg["hidden"]:
        if os.path.isdir(h):
            if h == "/tmp":
                own.add(k.mount("rvtmp", "/tmp", "tmpfs", MS_NOSUID | MS_NODEV, "mode=1777,size=64m"))
            else:
                k.mount("rvhide", h, "tmpfs", MS_NOSUID | MS_NODEV, "mode=0700")  # read-only after step 6

    # 5. only the required interpreter files return, at their own paths
    for st, item in zip(staged, cfg["keep"]):
        _create(item["path"], item["kind"])
        k.mount(st, item["path"], None, MS_BIND)
        k.umount(st)
    if staged:
        for st in staged:
            (os.rmdir if os.path.isdir(st) else os.unlink)(st)
        os.rmdir("/mnt/rv/keep")

    # 6. the new bind mounts, /mnt and the hiding tmpfs mounts become read-only; then every reachable
    #    mount except /proc, /dev/shm and the /tmp scratch is proved read-only
    return own, secure(k.read_mounts, k.locate, remount, own=frozenset(own), skip=skip)


def main(arg):
    try:
        cfg = json.loads(arg)
        k = Kernel()
        establish(k, cfg)
        os.chdir(cfg["work_mount"])
        k.drop_privileges()
        os.close(k.proc)
        argv = cfg["argv"]
        try:
            os.execvp(argv[0], argv)
        except OSError as exc:  # as `sh -c 'exec …'` did: the command itself could not be started
            os.write(2, f"rv-sandbox: cannot execute {argv[0]}: {exc.strerror}\n".encode("utf-8", "backslashreplace"))
            os._exit(126 if exc.errno == errno.EACCES else 127)
    except SetupError as exc:
        msg = str(exc)
    except Exception as exc:  # anything unexpected is a failure to establish isolation
        msg = f"{type(exc).__name__}: {exc}"
    os.write(2, ("rv-sandbox: " + msg + "\n").encode("utf-8", "backslashreplace"))
    os._exit(EXIT_SETUP)


if __name__ == "__main__":
    main(sys.argv[1])
