#!/usr/bin/env python3
"""Is the SDK under this Studio the accepted one? An independent check: standard library and git only.

    python3 -I scripts/studio-sdk-pin.py [--repo DIR] [--wheels DIR] [--python VENV_PYTHON]

Compares the checkout, and the wheels and installation when named, with the identities below. They are written here and read
from nowhere else. Exit 0: all equal. Exit 1: a difference, each one listed.
"""
import argparse, hashlib, re, subprocess, sys, zipfile
from pathlib import Path

ACCEPTED = {  # accepted under SDK-004C (sdk) and OXI O2 (src)
    "sdk": {"tree": "b891b732f38908e7a93205c196e2c1a8d0fdbe64", "package": "sdk/src/rlt_sdk", "name": "rlt_sdk", "version": "0.1.0.dev5"},
    "src": {"tree": "94988075c43424a2ec94e2d0c10222d6da340319", "package": "src/rlt_rv", "name": "rlt_rv", "version": "0.4.0+sdk004c"}}
DEPENDENCY = 'dependencies = ["rlt-sdk==0.1.0.dev5"]'
problems, notes = [], []
blob = lambda b: hashlib.sha1(b"blob %d\0" % len(b) + b).hexdigest()
bad = lambda s: problems.append(s)


def git(repo, *a):
    r = subprocess.run(["git", "-C", str(repo), *a], capture_output=True, text=True)
    return r.stdout if r.returncode == 0 else ""


def accepted_files(repo, top):
    """Path below the top directory -> blob, from the accepted tree itself."""
    out = {}
    for line in git(repo, "ls-tree", "-r", ACCEPTED[top]["tree"]).splitlines():
        meta, path = line.split("\t"); mode, _, h = meta.split()
        out[path] = (h, mode)
    return out


def compare(where, want, got):
    for n in sorted(set(want) | set(got)):
        if want.get(n) != got.get(n):
            bad(f"{where}: {n} is {'missing' if n not in got else 'added' if n not in want else 'changed'}")
    notes.append(f"{where}: {len(want)} accepted files compared")


def on_disk(root):
    out = {}
    for p in root.rglob("*"):
        if "__pycache__" in p.parts or p.is_dir() and not p.is_symlink():
            continue
        out[str(p.relative_to(root))] = "link" if p.is_symlink() else blob(p.read_bytes())
    return out


a = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
a.add_argument("--repo", default=str(Path(__file__).resolve().parent.parent)); a.add_argument("--wheels"); a.add_argument("--python")
a = a.parse_args(); repo = Path(a.repo).resolve()

package = {}
for top, x in ACCEPTED.items():
    files = accepted_files(repo, top)
    if not files:
        bad(f"{top}: the accepted tree {x['tree']} is not in this clone"); continue
    if git(repo, "rev-parse", f"HEAD:{top}").strip() != x["tree"]:
        bad(f"{top}/: tree at HEAD differs from the accepted tree")
    disk = {n: h for n, h in on_disk(repo / top).items() if ".egg-info/" not in n and not n.startswith("build/")}
    compare(f"checkout {top}/", {n: h for n, (h, _) in files.items()}, disk)
    inner = x["package"].split("/", 1)[1] + "/"
    package[x["name"]] = {n[len(inner):]: h for n, (h, _) in files.items() if n.startswith(inner)}
    notes.append(f"{x['name']}: {len(package[x['name']])} package files")

lines = (repo / "studio/pyproject.toml").read_text().splitlines()
if [l for l in lines if re.match(r"\s*(optional-)?dependencies\b", l)] != [DEPENDENCY]:
    bad(f"studio/pyproject.toml: the dependency line differs from {DEPENDENCY}")
if ("version = \"%s\"" % ACCEPTED["sdk"]["version"]) not in (repo / "sdk/pyproject.toml").read_text().splitlines():
    bad("sdk/pyproject.toml: version differs from the accepted one")

if a.wheels:
    for x in ACCEPTED.values():
        found = sorted(Path(a.wheels).glob(f"{x['name']}-*.whl"))
        if len(found) != 1 or found[0].name.split("-")[1] != x["version"]:
            bad(f"wheels: expected one {x['name']} {x['version']}, found {[f.name for f in found]}"); continue
        with zipfile.ZipFile(found[0]) as z:
            names = [n for n in z.namelist() if not n.endswith("/")]
            if len(names) != len(set(names)):
                bad(f"{found[0].name}: a file is listed twice")
            outside = [n for n in names if not n.startswith((x["name"] + "/", f"{x['name']}-{x['version']}.dist-info/"))]
            if outside:
                bad(f"{found[0].name}: files outside the package: {outside}")
            compare(f"wheel {found[0].name}", package.get(x["name"], {}), {n[len(x["name"]) + 1:]: blob(z.read(n)) for n in names if n.startswith(x["name"] + "/")})

if a.python:
    r = subprocess.run([a.python, "-I", "-c", "import sysconfig; print(sysconfig.get_paths()['purelib']); print(sysconfig.get_paths()['platlib'])"], capture_output=True, text=True)
    sites = sorted({Path(l) for l in r.stdout.splitlines()})
    if not sites:
        bad(f"{a.python}: no site directory")
    for site in sites:
        for f in [*site.glob("*.pth"), *site.glob("sitecustomize*"), *site.glob("usercustomize*")]:
            if f.name != "distutils-precedence.pth":
                bad(f"installation: {f.name} can change what is loaded")
        for x in ACCEPTED.values():
            info = sorted(p.name for p in site.glob(f"{x['name']}-*.dist-info"))
            if info != [f"{x['name']}-{x['version']}.dist-info"]:
                bad(f"installation: {x['name']} records {info}")
            root = site / x["name"]
            compare(f"installation {x['name']}", package.get(x["name"], {}), on_disk(root) if root.is_dir() and not root.is_symlink() else {})

print("\n".join(notes + [f"DIFFERENT {p}" for p in problems]))
print(f"SDK_PIN={'DIFFERENT' if problems else 'ACCEPTED'}")
sys.exit(bool(problems))
