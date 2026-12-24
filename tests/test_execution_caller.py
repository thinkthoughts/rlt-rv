"""RLT-RV-006B3: the 119 controls and 27 mutants on how a caller classifies an execution.

    python -m unittest tests.test_execution_caller
    python -m tests.test_execution_caller OUT.json      # the same controls, as a results file

Expected outcomes are read from docs/evidence/rlt-rv-006b3/amendment-001/effective.json; none is restated here. Three registered
expectations are missed, exactly as docs/evidence/rlt-rv-006b3/deviations.json says. Every group except
A, K, J10 and some AA controls runs real processes: the real checker, the real checker with an injected fault, or a small stand-in.
"""

from __future__ import annotations

import ast
import contextlib
import copy
import functools
import hashlib
import io
import json
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import types
import unittest
from pathlib import Path
from unittest import mock

from rlt_rv.correspondence.result import canonical
from rlt_rv.execution import __main__ as command
from rlt_rv.execution import caller, record
from rlt_rv.outcomes import SpecError, load_spec
from tests import test_execution_correspondence as B
from tests import test_execution_returned_results as T

ROOT, SRC = B.ROOT, B.SRC
REG = json.loads((ROOT / "docs/evidence/rlt-rv-006b3/amendment-001/effective.json").read_text(encoding="utf-8"))
ROWS = {c["id"]: c for c in REG["controls"]}
MISSED = {d["id"]: d["observed"] for d in json.loads((ROOT / "docs/evidence/rlt-rv-006b3/deviations.json").read_text(encoding="utf-8"))["deviations"]}
FROZEN, REGISTERED = "3ba94cb77ba236e1ba57ca4bbb77c2c0b9b530ba", "2c116d0a1f0960ac94c60d5042dca6ee8682f4d5"
PY = [sys.executable, "-B"]
KEPT = tempfile.TemporaryDirectory()
WORK = Path(KEPT.name).resolve()
# argv: template, edit, finish, omitted digest fields, then what the caller adds: record, --invocation, ID, --to, FILE
STAND_IN = r"""
import hashlib, json, os, signal, subprocess, sys, time
template, edit, finish, omit, record, _, invocation, _, place = sys.argv[1:]
doc = json.load(open(template)); doc["invocation"] = invocation
canon = lambda d: json.dumps(d, sort_keys=True, ensure_ascii=False, separators=(",", ":")).encode("utf-8", "surrogatepass")
sha = lambda d, *less: hashlib.sha256(canon({k: v for k, v in d.items() if k not in less})).hexdigest()
def inner():
    r = doc["result"]; r["exit"] = {"CONSISTENT": 0, "CONTRADICTED": 1, "NOT_ESTABLISHED": 3}.get(r["result"], 0); r["result_sha256"] = sha(r, "result_sha256")
def put(data=None):
    with open(place, "wb") as f: f.write(data if data is not None else json.dumps(doc).encode())
exec(edit)
if isinstance(doc, dict): doc["report_sha256"] = sha(doc, "report_sha256", *omit.split())
exec(finish)
"""


# ------------------------------------------------------------------ records and genuine reports
def second(b):
    b.claim["cases"].append(b.case("c2", ("equals", "some 5"), b"returned some 4\n"))
    return b


def other_digest(b):
    b.claim["cases"][0]["run"]["log"]["sha256"] = "0" * 64
    return b


BOXES = {"agree": B.count, "contradict": lambda: B.count(log=b"returned some 0\n"), "open": lambda: B.count(mode="partial"),
         "refused": lambda: other_digest(B.count()), "several": lambda: second(B.count()),
         "other": lambda: T.box(T.ROWS["G05"])}


@functools.lru_cache(maxsize=None)
def registered(kind: str) -> tuple[Path, str]:
    d = WORK / kind
    d.mkdir()
    p = BOXES[kind]().write(d)
    return p, B.sha(p.read_bytes())


@functools.lru_cache(maxsize=None)
def template(kind: str) -> Path:
    """A genuine report from an earlier invocation."""
    p, out = registered(kind)[0], WORK / f"{kind}.report.json"
    subprocess.run([*PY, "-m", "rlt_rv.execution", "report", str(p), "--invocation", "e" * 64, "--to", str(out)], check=True, timeout=120,
                   env={**os.environ, "PYTHONPATH": str(caller.PACKAGE.parent)})
    return out


GENUINE = functools.lru_cache(maxsize=None)(caller.identity)


class Env:
    """The caller and the checker under test. A mutant replaces one of them."""

    def __init__(self, module=caller, package=None, omit=""):
        self.module, self.package, self.omit = module, package, omit
        self.expected = GENUINE()
        if package:
            with mock.patch.object(caller, "PACKAGE", Path(package) / "rlt_rv"):
                self.expected = caller.identity()

    def run(self, command, kind="agree", path=None, timeout=60, **kw):
        p, digest = registered(kind)
        return self.module.classify(path or p, digest, timeout=timeout, command=command, **{"expected": self.expected, **kw})

    def stand_in(self, edit="", finish="put()", kind="agree", of=None, **kw):
        return self.run([sys.executable, "-S", "-c", STAND_IN, str(template(of or kind)), edit, finish, self.omit], kind, **kw)

    def checker(self, fault="", kind="agree", argv=("report",), **kw):
        return self.run(self.faulty(fault, argv), kind, **kw)

    def faulty(self, fault, argv=("report",)):
        path = f"import sys\nsys.path.insert(0, {str(self.package)!r})\n" if self.package else "import sys\n"
        return [*PY, "-c", f"{path}{FAULTS}\n{fault}\nfrom rlt_rv.execution.__main__ import main\nsys.exit(main(sys.argv[1:]))", *argv]


FAULTS = """
import os, signal
def failing(exc):
    def f(*a, **k): raise exc
    return f
def on_decide(f):
    from rlt_rv.execution import record
    record.decide = f
def after_put(f):
    from rlt_rv.execution import __main__ as m
    put = m._put
    def g(*a): put(*a); f()
    m._put = g
def half_written():
    import builtins
    from rlt_rv.execution import __main__ as m
    class Half:
        def __init__(self, *a): self.f = builtins.open(*a)
        def __enter__(self): return self
        def __exit__(self, *a): pass
        def write(self, data): self.f.write(data[:len(data) // 2]); self.f.flush(); os.kill(os.getpid(), signal.SIGKILL)
    m.open = Half
"""


def shell(script, *args):
    """sh -c SCRIPT with $1… = args, followed by what the caller adds."""
    return ["/bin/sh", "-c", script, "sh", *map(str, args)]


# ------------------------------------------------------------------ controls: id -> function(Env) giving outcomes
RUN = {
    "V01": lambda e: [e.checker()], "V02": lambda e: [e.checker(kind="contradict")], "V03": lambda e: [e.checker(kind="open")],
    "V04": lambda e: [e.checker(kind="refused")], "V05": lambda e: [e.checker(kind="several")],
    "V06": lambda e: [e.checker("os.write(1, b'o' * (3 << 20)); [os.write(2, b'e' * 65536) for _ in range(48)]")],
}
for n, status in enumerate((0, 1, 2, 3, 20, 21, 70), 1):
    RUN[f"E{n:02}"] = lambda e, s=status: [e.stand_in(finish=f"sys.exit({s})")]


def changed_record(e):
    d = Path(tempfile.mkdtemp(dir=WORK))
    p = BOXES["agree"]().write(d)
    p.write_text(p.read_text(encoding="utf-8").replace('"id": "T"', '"id": "U"'), encoding="utf-8")
    return e.checker(path=p)


def record_changed_at_start(e):
    d = Path(tempfile.mkdtemp(dir=WORK))
    p = BOXES["agree"]().write(d)
    return e.checker(f"p = {str(p)!r}; t = open(p).read(); open(p, 'w').write(t.replace('\"id\": \"T\"', '\"id\": \"U\"'))", path=p)


def input_changed(e):
    d = Path(tempfile.mkdtemp(dir=WORK))
    p = BOXES["agree"]().write(d)
    (d / "program.lean").write_text("changed", encoding="utf-8")
    return e.checker(path=p)


def exchanged(e):
    """Two invocations at once. Each stand-in signs its report with the other's identifier."""
    d, out = Path(tempfile.mkdtemp(dir=WORK)), [None, None]
    swap = ("p, q = '{0}/{1}', '{0}/{2}'; open(p + '.new', 'w').write(invocation); os.rename(p + '.new', p)\n"
            "while not os.path.exists(q): time.sleep(.01)\ndoc['invocation'] = open(q).read()")

    def one(i):
        out[i] = e.stand_in(swap.format(d, i, 1 - i))
    ts = [threading.Thread(target=one, args=(i,)) for i in (0, 1)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    return out


RUN |= {
    "S01": lambda e: [e.stand_in("doc['invocation'] = 'e' * 64")],
    "S02": lambda e: [e.stand_in("doc['invocation'] = 'e' * 64; doc['record_sha256'] = '%s'" % registered("agree")[1], of="contradict")],
    "S03": lambda e: [e.stand_in(of=k) for k in ("other", "contradict", "refused")],
    "S04": lambda e: [changed_record(e), e.checker(path=WORK / "absent.json")], "S05": lambda e: [record_changed_at_start(e)],
    "S06": lambda e: [e.stand_in("doc['checker']['version'] = '0.0.1'")], "S07": lambda e: [e.stand_in("doc['checker']['source_sha256'] = 'a' * 64")],
    "S08": exchanged, "S09": lambda e: [e.run(shell('cp "$1" "$6"', template("agree")))], "S10": lambda e: [input_changed(e)],
}


def paths(x, schema, root, at=()):
    """(path, required) for every field that a schema names and a document holds."""
    if "$ref" in schema:
        schema = root["$defs"][schema["$ref"].rsplit("/", 1)[1]]
    if isinstance(x, dict):
        for k, s in schema.get("properties", {}).items():
            if k in x:
                yield (*at, k), k in schema.get("required", ())
                yield from paths(x[k], s, root, (*at, k))
    elif isinstance(x, list) and x and "items" in schema:
        yield from paths(x[0], schema["items"], root, (*at, 0))


@functools.lru_cache(maxsize=None)
def every_field(needed: bool) -> list[str]:
    """Python expressions for fields of a genuine report, envelope and result."""
    doc, out = json.loads(template("agree").read_text(encoding="utf-8")), []
    for name, part, at in (("report-1", doc, ()), ("correspondence-2", doc["result"], ("result",))):
        root = json.loads((record.DATA / f"execution-{name}.schema.json").read_text(encoding="utf-8"))
        out += ["doc" + "".join(f"[{k!r}]" for k in p) for p, required in paths(part, root, root, at) if required or not needed]
    return [x for x in out if x != "doc['report_sha256']"]


RAW = {
    "M01": ["put(b'')"], "M02": [f"b = json.dumps(doc).encode(); put(b[:len(b) * {n} // 10])" for n in range(1, 10)], "M03": ["put(json.dumps(doc).encode() * 2)"],
    "M04": ["put(json.dumps(doc).encode().replace(b'{', b'{\"outcome\": \"REFUSED\", ', 1))", "put(json.dumps(doc).encode().replace(b'\"scope\"', b'\"id\": \"x\", \"scope\"', 1))"],
    "M10": ["put(b'\\xff' + json.dumps(doc).encode())"], "M11": ["put(json.dumps(doc).encode() + b' ' * (64 << 20))"],
}
EDITS = {
    "M05": ["doc['more'] = 1", "doc['result']['more'] = 1", "doc['checker']['more'] = 1", "doc['result']['cases'][0]['more'] = 1"],
    "M08": ["doc['format'] = 'rlt-rv/execution-report/2'", "doc['result']['format'] = 'rlt-rv/execution-correspondence/1'"], "M09": ["doc = doc['result']"],
    "M10": ["doc['result']['reading']['text'] = '\\ud800'"], "M12": ["doc['checker']['version'] = float('nan')", "doc['result']['exit'] = float('inf')"],
    "M13": ["doc['result'] = None", "doc['refusal'] = {'code': 'X', 'message': ''}", "doc['outcome'] = 'REFUSED'", "doc['outcome'] = 'EXECUTION_FAILURE'"],
    "M14": ["doc['invocation'] = 'E' * 64", "doc['invocation'] = invocation[:63]", "doc['invocation'] = ''"],
    "D01": [], "D02": [], "D03": ["c = doc['result']['cases'][0]; c['rule'] = '%s'; inner()" % r for r in ("X1", "X2", "X6")],
    "D04": ["doc['result']['exit'] = 1; doc['result']['result_sha256'] = sha(doc['result'], 'result_sha256')"], "D05": [], "D06": [], "D07": [],
    "D08": [f"c = doc['result']['cases'][0]; {x}; inner()" for x in (
        "c['value'] = 'some 6'", "c['line'] = 'returned some 6'", "c['theorem_says']['value'] = 'some 6'", "c['inputs'][0]['value'] = '6'", "c['log_sha256'] = 'a' * 64",
        "c['run_status'] = 'CRASHED'", "c['program']['declaration'] = 'O3.stuck'", "doc['result']['reading']['by'] = 'someone else'", "doc['result']['id'] = 'U'",
        "doc['result']['proof']['theorem'] = 'O3.count_eq'", "doc['result']['contract']['theorem'] = 'O3.count_eq'", "doc['result']['record_sha256'] = 'a' * 64")],
    "D09": ["doc['result']['proof']['closure_outcomes']['nanoda'] = 'FAIL'; inner()", "doc['result']['proof']['status'] = 'REJECTED'; inner()",
            "doc['result']['proof']['axioms']['admitted'] = ['sorryAx']; inner()", "doc['result']['proof']['closure_outcomes'] = {}; inner()"],
    "D10": ["doc['result']['reading']['checked'] = True; inner()"], "D11": ["doc['result']['decided_by'] = ['c9']; inner()", "doc['result']['decided_by'] = []; inner()"],
    "D12": ["c = doc['result']['cases'][0]; c['returns_established'] = False; c['returns_open_because'] = %r; inner()" % x for x in ("no evidence", "")]
    + ["c = doc['result']['cases'][0]; c['returns_established'] = False; inner()", "doc['result']['contract']['reason'] = 'shape'; inner()", "doc['result']['contract']['form'] = None; inner()"],
    "D13": ["doc['result']['result_sha256'] = 'a' * 64"],
}
for cid in ("M05", "M08", "M09", "M10", "M12", "M13", "M14", "D03", "D04", "D08", "D09", "D10", "D11", "D12", "D13", *RAW):
    RUN[cid] = lambda e, c=cid: [e.stand_in(x) for x in EDITS.get(c, ())] + [e.stand_in(finish=x) for x in RAW.get(c, ())]
WORDS = {"agree": "CONSISTENT", "contradict": "CONTRADICTED", "open": "NOT_ESTABLISHED"}
RUN |= {
    "M06": lambda e: [e.stand_in(f"del {x}") for x in every_field(True)] + [e.stand_in(finish="del doc['report_sha256']; put()")],
    "M07": lambda e: [e.stand_in(f"{x} = {{'x': []}} if not isinstance({x}, dict) else 5") for x in every_field(False)],
    "M15": lambda e: [e.stand_in(finish=f"{x}; put()") for x in ("doc['invocation'] = 'a' * 64", "doc['record_sha256'] = 'a' * 64", "doc['result']['result'] = 'CONTRADICTED'",
                                                                   "doc['result']['cases'][0]['value'] = 'some 6'", "doc['report_sha256'] = 'a' * 64")],
    "M16": lambda e: [e.stand_in(finish=x) for x in ("real = place; place += '.real'; put(); os.symlink(place, real)", "os.mkdir(place)", "os.mkfifo(place)")],
    "D01": lambda e: [e.stand_in(f"doc['result']['result'] = {w!r}; inner()", kind=k) for k in WORDS for w in WORDS.values() if w != WORDS[k]],
    "D02": lambda e: [e.stand_in(f"r = doc['result']; r['result'] = r['cases'][0]['result'] = {w!r}; inner()", kind=k) for k in WORDS for w in WORDS.values() if w != WORDS[k]],
    "D05": lambda e: [e.stand_in(x, kind="several") for x in ("r = doc['result']; r['cases'].pop(); r['result'] = 'CONSISTENT'; r['decided_by'] = ['c1']; r['scope'] = '1 case'; inner()",
                                                             "doc['result']['cases'] = []; inner()")],
    "D06": lambda e: [e.stand_in("r = doc['result']; r['cases'].append(dict(r['cases'][0], id='c9')); r['decided_by'].append('c9'); r['scope'] = '2 cases'; inner()")],
    "D07": lambda e: [e.stand_in("r = doc['result']; r['cases'].append(r['cases'][0]); inner()"), e.stand_in("r = doc['result']; r['cases'][1] = r['cases'][0]; inner()", kind="several")],
    "I01": lambda e: [e.stand_in()], "I07": lambda e: [e.stand_in(finish="put(); sys.exit(20)", kind="refused")], "I08": lambda e: [e.stand_in(finish="put(); sys.exit(2)", kind="refused")],
    "I09": lambda e: [e.run(shell('cp "$1" "$6"; exit 137', template("agree"))), e.stand_in(finish="put(); sys.exit(137)")],
    "P01": lambda e: [e.checker("on_decide(lambda c: os.kill(os.getpid(), signal.SIGKILL))")], "P02": lambda e: [e.checker("on_decide(lambda c: os.kill(os.getpid(), signal.SIGSEGV))")],
    "P03": lambda e: [e.stand_in(finish="put(); os.kill(os.getpid(), signal.SIGTERM)")], "P04": lambda e: [e.stand_in(finish="time.sleep(60)", timeout=0.5)],
    "P05": lambda e: [e.stand_in(finish="put(); time.sleep(60)", timeout=1)], "P06": lambda e: [e.stand_in(finish="put(); subprocess.Popen(['sleep', '60'])", timeout=1)],
    "P07": lambda e: [e.run(["/nonexistent/checker"])], "P08": lambda e: [e.run([str(registered("agree")[0])])], "P09": lambda e: [e.checker("on_decide(lambda c: os._exit(1))")],
    "P10": lambda e: [e.checker("import resource; on_decide(lambda c: (resource.setrlimit(resource.RLIMIT_AS, (1 << 29, 1 << 29)), bytearray(1 << 30)))")],
    "J01": lambda e: [e.checker("on_decide(failing(RuntimeError('injected')))")], "J02": lambda e: [e.checker("from rlt_rv.backends import lean_export; lean_export.read = failing(MemoryError())")],
    "J03": lambda e: [e.checker("from rlt_rv.execution.statement import Statements; Statements.returns = failing(RecursionError())")],
    "J04": lambda e: [e.checker("on_decide(failing(KeyboardInterrupt()))")], "J05": lambda e: [e.checker("on_decide(failing(SystemExit(0)))")],
    "J06": lambda e: [e.checker("on_decide(failing(SystemExit(20)))")], "J07": lambda e: [e.checker("raise ImportError('injected')")],
    "J08": lambda e: [e.checker("from rlt_rv.execution import caller; caller.digest = failing(RuntimeError())")], "J09": lambda e: [e.checker("after_put(failing(RuntimeError()))")],
    "J10": lambda e: caller_fails(e),
    "W01": lambda e: [e.checker("half_written()")], "W02": lambda e: [e.checker("import resource; resource.setrlimit(resource.RLIMIT_FSIZE, (1000, 1000))")],
    "W03": lambda e: [e.checker("os.fsync = failing(OSError(5, 'injected'))")], "W04": lambda e: [e.checker("os.link = failing(OSError(13, 'injected'))")],
    "W05": lambda e: [e.checker(f"import shutil; shutil.copy({str(template('agree'))!r}, sys.argv[-1])")],
    "W06": lambda e: [e.checker("after_put(lambda: os.kill(os.getpid(), signal.SIGKILL))")], "W07": lambda e: [e.checker("import shutil; shutil.rmtree(os.path.dirname(sys.argv[-1]))")],
    "AA02": lambda e: [e.run(shell('"$@"; exit 0', *e.faulty("on_decide(failing(RuntimeError()))")))],
    "AA03": lambda e: [e.run(shell('old="$1"; shift; "$@"; for to in "$@"; do :; done; cp "$old" "$to"; exit 0', template("agree"), *e.faulty("on_decide(failing(RuntimeError()))")))],
    "AA04": lambda e: [e.run(shell("echo CONSISTENT; exit 0"))], "AA05": lambda e: [e.checker("on_decide(lambda c: os.abort())")],
    "AA06": lambda e: [e.checker("import traceback; traceback.print_exc = failing(RuntimeError()); on_decide(failing(RuntimeError()))")],
    "AA07": lambda e: [e.checker("os.link = lambda *a: os._exit(0)")],
}
FORGED = ("r = doc['result']; c = r['cases'][0]; c.update(result='CONSISTENT', rule='X7', reason='an accepted theorem states the value that was returned', "
          "returns_established=True, returns_open_because=None); r['result'] = 'CONSISTENT'; r['contract'].update(form='equation', reason=None); inner()")
RUN["D12"] = lambda e, plain=RUN["D12"]: plain(e) + [e.stand_in(FORGED, kind="open")]  # termination claimed where the record registers no evidence
for n, status in {"I02": 1, "I03": 2, "I04": 3, "I05": 21, "I06": 70}.items():
    RUN[n] = lambda e, s=status: [e.stand_in(finish=f"put(); sys.exit({s})")]


def caller_fails(e):
    out = []
    for name in ("digest", "_rebuilt", "_read"):
        with mock.patch.object(e.module, name, mock.Mock(side_effect=ZeroDivisionError("injected"))):
            out.append(e.stand_in())
    return out


def seen(o) -> tuple:
    return o.kind, o.verdict if o.kind == "VERDICT" else o.code


def leaves_nothing(e, fault) -> bool:
    """`report`, started directly with a fault, leaves no file under the requested name."""
    out = side_file("report.json")
    direct(e, fault, "report", registered("agree")[0], "--invocation", "a" * 64, "--to", out)
    return not out.exists()


ENV = {**os.environ, "PYTHONPATH": str(caller.PACKAGE.parent)}


def as_registered(cid, e, want=None, out=None) -> bool:
    want = tuple(want or (ROWS[cid]["outcome"], ROWS[cid]["detail"]))
    out = out or RUN[cid](e)
    ok = bool(out) and all(seen(o) == want and (o.verdict is None) is (o.kind != "VERDICT") for o in out)
    return ok and (cid != "W01" or leaves_nothing(e, "half_written()"))


# ------------------------------------------------------------------ A, AA and K
def side_file(name="") -> Path:
    return Path(tempfile.mkdtemp(dir=WORK)) / (name or "seen")


def alive(pid: int) -> bool:
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        with contextlib.suppress(OSError):
            os.kill(pid, 0)
            return not Path("/proc/self").exists()
        return False


def A01(e):
    good = e.checker()
    return good.verdict == "CONSISTENT" and all(o.verdict is None and o.code and o.detail for o in (
        e.checker(kind="refused"), e.stand_in(finish="pass"), e.stand_in(finish="sys.exit(1)"), e.stand_in("doc['invocation'] = 'e' * 64")))


def A02(e):
    n = 0
    for o in (e.checker(), e.checker(kind="contradict"), e.checker(kind="refused"), e.stand_in(finish="pass")):
        try:
            bool(o)
        except TypeError:
            n += 1
    return n == 4


def statuses(e) -> list:
    return [(o.process["exit_status"], *seen(o)) for o in (e.checker(kind=k) for k in ("agree", "contradict", "open", "refused"))]


def A03(e):
    return {s for s, *_ in statuses(e)} == {0}


def A04(e):
    ids = {e.run(["/nonexistent"]).invocation for _ in range(50)}
    with mock.patch("secrets.token_hex", lambda n: "b" * 2 * n):
        return len(ids) == 50 and e.run(["/nonexistent"]).invocation == "b" * 64


def A05(e):
    f = side_file()
    o = e.stand_in(finish=f"d = os.path.dirname(place); s = os.stat(d); open({str(f)!r}, 'w').write(json.dumps([d, s.st_mode & 0o777, s.st_uid, os.listdir(d)])); print('why', file=sys.stderr); sys.exit(9)")
    folder, mode, uid, listed = json.loads(f.read_text())
    return (mode, uid, listed, os.path.exists(folder)) == (0o700, os.getuid(), [], False) and o.process["exit_status"] == 9 and "why" in o.process["stderr"] and o.process["seconds"] > 0


def A06(e):
    o = e.stand_in(finish="sys.stdout.write(json.dumps(doc)); sys.stderr.write(json.dumps(doc))")
    return seen(o) == ("EXECUTION_FAILURE", "NO_REPORT")


def shared_words() -> list[str]:
    out = []
    for w in ("VERDICT", "REFUSED", "EXECUTION_FAILURE", "CALLER_ERROR", *(c["failure"] for c in REG["conditions"])):
        with contextlib.suppress(SpecError):
            load_spec().check_outcome(w)
            out.append(w)
    return out


def A07(e):
    return not shared_words()


def A08(e):
    d = registered("agree")[0].parent
    before = {p.name: p.read_bytes() for p in d.iterdir()}
    e.checker("on_decide(failing(RuntimeError()))")
    e.checker()
    return before == {p.name: p.read_bytes() for p in d.iterdir()}


def A09(e):
    return all((o.record_sha256, o.checker, len(o.invocation)) == (registered("agree")[1], e.expected, 64) for o in (e.checker(), e.stand_in(finish="pass")))


def A10(e):
    f = side_file()
    e.stand_in(finish=f"open({str(f)!r}, 'a').write('x'); sys.exit(1)")
    return f.read_text() == "x"


def A11(e):
    f = side_file()
    e.stand_in(finish=f"p = subprocess.Popen(['sleep', '30']); open({str(f)!r}, 'w').write(f'{{os.getpid()}} {{p.pid}}'); time.sleep(30)", timeout=1.5)
    pids = [int(x) for x in f.read_text().split()]
    for _ in range(100):
        if not any(map(alive, pids)):
            return True
        threading.Event().wait(0.02)
    [os.kill(p, 9) for p in pids if alive(p)]
    return False


def AA01(e):
    return statuses(e) == [(0, "VERDICT", "CONSISTENT"), (0, "VERDICT", "CONTRADICTED"), (0, "VERDICT", "NOT_ESTABLISHED"), (0, "REFUSED", "DIGEST_MISMATCH")]


def AA08(e):
    o = e.checker(kind="refused")
    return (o.kind, o.verdict, o.process["exit_status"], o.code) == ("REFUSED", None, 0, "DIGEST_MISMATCH")


def AA09(e):
    p = subprocess.run([*PY, "-m", "rlt_rv.execution", "check", "--help"], capture_output=True, text=True, env=ENV, timeout=60)
    text = " ".join(p.stdout.split())
    return p.returncode == 0 and "DEPRECATED" in text and "unsuitable for acceptance-grade verification" in text


def AA10(e):
    """Nothing outside the package mentions it, only the caller starts processes, and the function that sees the exit status names no verdict."""
    for d in ("src", "sdk/src", "studio/src"):
        for p in (ROOT / d).rglob("*.py"):
            tree, inside = ast.parse(p.read_text(encoding="utf-8")), SRC in p.parents
            for n in ast.walk(tree):
                mods = [a.name for a in n.names] + [f"{'.' * n.level}{n.module or ''}"] if isinstance(n, ast.ImportFrom) else [a.name for a in n.names] if isinstance(n, ast.Import) else []
                if not inside and (any(m.split(".")[-1] == "execution" or ".execution." in f".{m}." for m in mods) or isinstance(n, ast.Constant) and "rlt_rv.execution" in str(n.value)):
                    return False
                if inside and p.name != "caller.py" and {"subprocess", "multiprocessing"} & set(mods):
                    return False
    run = next(n for n in ast.parse((SRC / "caller.py").read_text(encoding="utf-8")).body if getattr(n, "name", "") == "_run")
    words = {getattr(n, "id", None) or getattr(n, "attr", None) or getattr(n, "value", None) for n in ast.walk(run) if isinstance(n, (ast.Name, ast.Attribute, ast.Constant))}
    return not {str(w) for w in words} & {"CONSISTENT", "CONTRADICTED", "NOT_ESTABLISHED", "VERDICT", "REFUSED", "EXIT"}


def AA11(e):
    text = (ROOT / "docs/RLT-RV-006B3-EVIDENCE.md").read_text(encoding="utf-8")
    parts = dict(p.split("\n", 1) for p in text.split("\n## ")[1:])
    return {"Guarantees offered for acceptance", "Known limitations"} <= set(parts) and "Finding 002 stays open for 006B and 006B2" in parts["Known limitations"]


def K01(e):
    """Beside the command module of the frozen candidate, whose checker files are the same bytes."""
    old = types.ModuleType("rlt_rv.execution.frozen_main")
    old.__package__ = "rlt_rv.execution"
    exec(compile(T.git("show", f"{FROZEN}:src/rlt_rv/execution/__main__.py"), "frozen __main__", "exec"), old.__dict__)
    boxes = [m()[0] for c in B.EXPECT for m in B.builders(c)] + [T.box(r, m) for r in T.ROWS.values() for m in T.MODES]
    for b in boxes:
        with tempfile.TemporaryDirectory() as t, B.fast():
            p, got = str(b.write(Path(t).resolve())), []
            for main in (old.main, command.main):
                with contextlib.redirect_stdout(io.StringIO()) as out, contextlib.redirect_stderr(io.StringIO()) as err:
                    got.append((main(["check", p]), out.getvalue(), err.getvalue()))
            if got[0] != got[1]:
                return False
    return True


def direct(e, fault, *argv):
    return subprocess.run([*e.faulty(fault, ()), *map(str, argv)], capture_output=True, text=True, timeout=60, env=ENV)


def K02(e):
    p = direct(e, "on_decide(failing(RuntimeError()))", "check", registered("agree")[0])
    return (p.returncode, p.stdout) == (70, "")


def legacy_writes(e) -> list[str]:
    f, g, h = side_file(), side_file(), side_file()
    f.write_text("mine")
    p = direct(e, "", "check", registered("agree")[0], "--out", f)
    q = direct(e, "import resource; resource.setrlimit(resource.RLIMIT_FSIZE, (1000, 1000))", "check", registered("agree")[0], "--out", g)
    direct(e, "half_written()", "check", registered("agree")[0], "--out", h)
    part = "no file"
    if h.exists():
        part = "a complete file"
        try:
            json.loads(h.read_text(encoding="utf-8"))
        except ValueError:
            part = "a partial file that is no valid JSON"
    return ["after an error: " + ("no file" if q.returncode == 2 and not g.exists() else "a file"),
            "existing file: " + ("untouched" if (p.returncode, f.read_text()) == (2, "mine") else "changed"), f"after SIGKILL: {part}"]


def K03(e):
    return legacy_writes(e) == ["after an error: no file", "existing file: untouched", "after SIGKILL: no file"]


def K04(e):
    argv = ("axioms", B.DATA / "o3/Axioms.ndjson", "O3.plain", "O3.wished", "O3.compiled")
    ok, bad = direct(e, "", *argv), direct(e, "from rlt_rv.backends import lean_export; lean_export.read = failing(RuntimeError())", *argv)
    want = json.dumps(record.export_axioms(argv[1], list(argv[2:])), indent=1, sort_keys=True, ensure_ascii=False) + "\n"
    return (ok.returncode, ok.stdout, bad.returncode, bad.stdout) == (0, want, 70, "")


def K05(e):
    same = ["src/rlt_rv/execution/record.py", "src/rlt_rv/execution/statement.py", "src/rlt_rv/execution/axioms.py", "src/rlt_rv/execution/__init__.py"]
    same += [f"{d}/execution-{n}.schema.json" for d in ("spec", "src/rlt_rv/data") for n in ("claim-1", "claim-2", "termination-1", "correspondence-1", "correspondence-2")]
    a, b = ((ROOT / d / "execution-report-1.schema.json").read_bytes() for d in ("spec", "src/rlt_rv/data"))
    return a == b and all((ROOT / n).read_bytes() == T.git("show", f"{FROZEN}:{n}") for n in same)


def K06(e):
    """Their results files again; their test files run beside this one."""
    if e != "results":
        return True
    d = ROOT / "docs/evidence/rlt-rv-006b2"
    return all(json.loads((d / f).read_text(encoding="utf-8")) == json.loads(json.dumps(m.results())) for f, m in (("results.json", T), ("results-006b-controls.json", B)))


def K07(e):
    return T.git("diff", "--name-only", "--diff-filter=a", REGISTERED).decode().split() in ([], ["src/rlt_rv/execution/__main__.py"])


def K08(e):
    return not T.git("diff", "--name-only", "--diff-filter=a", T.BASE)


def K09(e):
    p = subprocess.run([*PY, str(ROOT / "docs/evidence/rlt-rv-006b2/crash_classification.py"), str(e.package and e.package.parent or ROOT)], capture_output=True, text=True, timeout=300)
    rows = [json.loads(x) for x in p.stdout.splitlines()]
    return len(rows) == 13 and rows[0]["result"] == "CONSISTENT" and all(r["exit"] == 2 for r in rows[1:-1]) and rows[-1]["exit"] == 70


PROPERTIES = {f.__name__: f for f in (A01, A02, A03, A04, A05, A06, A07, A08, A09, A10, A11, AA01, AA08, AA09, AA10, AA11)}
COMPATIBLE = {f.__name__: f for f in (K01, K02, K03, K04, K05, K06, K07, K08, K09)}
NEED_GIT = ("K01", "K05", "K07", "K08")

# ------------------------------------------------------------------ Y
CAUGHT = "    except Failure as exc:\n"


def instead(condition, kind, verdict):
    return [(CAUGHT, f'{CAUGHT}        if {condition}:\n            return Outcome({kind}, {verdict!r}, exc.code, str(exc), **about)\n')]


def unread(text):
    return [(f"_need({text}", f"_need(True or {text}")]


CALLER = {
    "Y01": unread("hashlib.sha256(data)"), "Y02": unread("not late"), "Y03": unread("p.returncode >= 0"), "Y04": unread("p.returncode == 0"),
    "Y05": [(" | os.O_NOFOLLOW", ""), ("_need(stat.S_ISREG", "_need(True or stat.S_ISREG")], "Y06": [("                _validate(part, root, root, name)\n", "")],
    "Y07": unread("digest(report)"), "Y08": unread('report["invocation"]'), "Y09": unread('report["record_sha256"]'), "Y10": unread('report["checker"]'), "Y12": unread("canonical(_rebuilt"),
    "Y13": instead('process.get("exit_status") == 1', "VERDICT", "CONTRADICTED"), "Y14": instead('process.get("exit_status") == 0', "VERDICT", "CONSISTENT"),
    "Y15": instead("True", "VERDICT", "NOT_ESTABLISHED"), "Y16": instead("True", "REFUSED", None),
    "Y17": [('raise TypeError("an outcome is neither true nor false: compare its kind and its verdict")', 'return self.verdict == "CONSISTENT"')],
    "Y18": [("        return Outcome(VERDICT, result", '        LAST.append(result["result"])\n        return Outcome(VERDICT, result'), (CAUGHT, f"{CAUGHT}        if LAST:\n            return Outcome(EXECUTION_FAILURE, LAST[-1], exc.code, str(exc), **about)\n"),
            ("MAX_REPORT, TAIL", "LAST: list = []\nMAX_REPORT, TAIL")],
    "Y19": [("stdout=subprocess.DEVNULL", 'stdout=os.open(folder + "/out.json", os.O_CREAT | os.O_WRONLY)'), ("fd = os.open(place,", 'fd = os.open(place if place.exists() else place.with_name("out.json"),')], "Y20": [("secrets.token_hex(32)", 'f"{time.time_ns():064x}"')],
    "Y21": [("os.killpg(p.pid", "os.kill(p.pid")], "Y28": instead('exc.code == "NO_REPORT"', "VERDICT", "CONSISTENT"),
}
CHECKER = {
    "Y22": [("__main__.py", "FAILED = 70", "FAILED = 1")], "Y23": [("__main__.py", 'f"{path}.{secrets.token_hex(4)}.partial"', "path"), ("__main__.py", "            os.link(part, path)", "            return"), ("__main__.py", "if os.path.lexists(part)", "if False")],
    "Y24": [("__main__.py", "os.link(part, path)", "os.replace(part, path)")],
    "Y25": [("__main__.py", '"\\n")\n    return 0', '"\\n")\n    return result["exit"] if result else 0')],
    "Y26": [("caller.py", 'if k != "report_sha256"', 'if k not in ("report_sha256", "invocation")')], "Y27": [("__main__.py", '"\\n")\n    return 0', '"\\n")\n    return 0 if result else 21')],
}


def patched(text, changes, name):
    for old, new in changes:
        assert text.count(old) == 1, (name, old, text.count(old))
        text = text.replace(old, new)
    return text


def mutant(mid) -> Env:
    module, package = caller, None
    changes = CALLER.get(mid) or [(a, b) for f, a, b in CHECKER[mid] if f == "caller.py"]
    if changes:
        module = types.ModuleType(f"rlt_rv.execution.{mid}_caller")
        module.__file__, module.__package__ = str(SRC / "caller.py"), "rlt_rv.execution"
        sys.modules[module.__name__] = module
        exec(compile(patched((SRC / "caller.py").read_text(encoding="utf-8"), changes, mid), f"{mid} caller", "exec"), module.__dict__)
        del sys.modules[module.__name__]
    if mid in CHECKER:
        package = WORK / mid / "src"
        if not package.exists():
            shutil.copytree(caller.PACKAGE, package / "rlt_rv", ignore=shutil.ignore_patterns("__pycache__"))
            (package.parent / "tests").symlink_to(ROOT / "tests")
            (package.parent / "docs").symlink_to(ROOT / "docs")
            for f in {f for f, *_ in CHECKER[mid]}:
                q = package / "rlt_rv/execution" / f
                q.write_text(patched(q.read_text(encoding="utf-8"), [(a, b) for g, a, b in CHECKER[mid] if g == f], mid), encoding="utf-8")
    return Env(module, package, "invocation" if mid == "Y26" else "")


def missed_as_recorded(cid, e) -> bool:
    return as_registered(cid, e, MISSED[cid]) if cid in RUN else {"A07": lambda e: shared_words(), "K03": legacy_writes}[cid](e) == MISSED[cid]


def holds(cid, e) -> bool:
    if cid in RUN:
        return as_registered(cid, e)
    return bool((PROPERTIES.get(cid) or COMPATIBLE[cid])(e))


def detected(m) -> list[str]:
    """The registered controls that this mutant fails. V01 must still pass, or a mutant would be broken in general."""
    e = mutant(m["id"])
    assert m["id"] in ("Y25",) or as_registered("V01", e), m["id"]
    return [c for c in m["detected_by"] if c not in MISSED and not holds(c, e)]


def due(m) -> list[str]:
    """The registered detections, less the controls whose own expectation is missed."""
    return [c for c in m["detected_by"] if c not in MISSED]


class Controls(unittest.TestCase):
    def test_every_registered_control_is_implemented_once(self):
        self.assertEqual((set(RUN), len(ROWS)), (set(ROWS), len(REG["controls"])))
        self.assertEqual((set(PROPERTIES), set(COMPATIBLE)), ({c["id"] for c in REG["properties"]}, {c["id"] for c in REG["compatibility"]}))
        self.assertEqual((len(RUN) + len(PROPERTIES) + len(COMPATIBLE), len(CALLER) + len(CHECKER)), (119, 27))
        self.assertEqual({m["id"] for m in REG["mutants"]}, set(CALLER) | set(CHECKER))

    def test_outcomes(self):
        for cid in ROWS:
            with self.subTest(cid):
                out = RUN[cid](Env())
                self.assertTrue(as_registered(cid, Env(), MISSED.get(cid), out), {(*seen(o), o.detail) for o in out})

    def test_properties_and_compatibility(self):
        have = T.history()
        for cid, f in {**PROPERTIES, **COMPATIBLE}.items():
            with self.subTest(cid):
                if cid in NEED_GIT and not have:
                    self.skipTest("needs the git history")
                self.assertTrue(missed_as_recorded(cid, Env()) if cid in MISSED else f(Env()))

    def test_mutants_are_detected(self):
        for m in REG["mutants"]:
            with self.subTest(m["id"]):
                self.assertEqual(detected(m), due(m))


def results() -> dict:
    e, rows = Env(), {}
    for cid, c in ROWS.items():
        got = RUN[cid](e)
        rows[cid] = {"registered": [c["outcome"], c["detail"]], "observed": sorted({"/".join(map(str, seen(o))) for o in got}), "variants": len(got), "ok": as_registered(cid, e, out=got)}
    for c in REG["properties"] + REG["compatibility"]:
        rows[c["id"]] = {"registered": c["title"], "ok": bool(K06("results") if c["id"] == "K06" else holds(c["id"], e))}
    for cid in MISSED:
        rows[cid]["deviation_as_recorded"] = missed_as_recorded(cid, e)
    muts = {m["id"]: {"registered": m["detected_by"], "detected_by": got, "ok": got == due(m)} for m in REG["mutants"] for got in [detected(m)]}
    return {"format": "rlt-rv-006b3/results/1", "controls": rows, "mutants": muts,
            "summary": {"controls": f"{sum(r['ok'] for r in rows.values())}/{len(rows)}", "recorded_deviations": sorted(MISSED), "mutants": f"{sum(m['ok'] for m in muts.values())}/{len(muts)}"}}


if __name__ == "__main__":
    if not T.history():
        sys.exit("needs the git history of 006B2 and its base")
    doc = results()
    Path(sys.argv[1]).write_text(json.dumps(doc, indent=1, sort_keys=True, ensure_ascii=False) + "\n", encoding="utf-8")
    print(json.dumps(doc["summary"]))
    sys.exit(not all(x["ok"] or x.get("deviation_as_recorded") for x in [*doc["controls"].values(), *doc["mutants"].values()]))
