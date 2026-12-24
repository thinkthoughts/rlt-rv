"""What the 006B checker accepts as termination evidence, tried with theorems that both kernels accept.

    PYTHONPATH=src:. python termination_probe.py        # from the root of a checkout of 8ca8ed8

`O3.stuck_eq : O3.stuck i = none` says that O3.stuck never returns. `RLT.Case.unused_ne : RLT.Case.unused ≠ some 0` says
nothing about termination. Both name their program, which is all that 006B's tie asks. The runs are synthetic.
"""
from rlt_rv.execution import record
from tests import test_execution_correspondence as T


def show(title, box):
    r = T.outcome(box, record.check)
    print(f"{title}: {r['result']}, termination evidence used: {r['contract']['termination']['used']}")


exec_lean = T.fixture("o3/Exec.lean")
b = T.Box("O3.stuck_eq", "O3.stuck", exec_lean, "Exec", ("equals", "none"), b"returned none\n", mode="partial")
show("no evidence", b)
b = T.Box("O3.stuck_eq", "O3.stuck", exec_lean, "Exec", ("equals", "none"), b"returned none\n", mode="partial")
b.evidence(theorem="O3.stuck_eq")
show("a theorem of divergence as termination evidence", b)
b = T.Box("RLT.Case.unused_ne", "RLT.Case.unused", T.fixture("o3/D1_velvet.lean"), "VelvetC16", ("equals", "none"), b"returned none\n", mode="partial")
b.evidence(theorem="RLT.Case.unused_ne")
show("a theorem about something else as termination evidence", b)
b = T.count(mode="partial")
b.evidence(theorem="O3.stuck_eq")
show("a theorem about another program (006B control T08)", b)
b = T.count(mode="partial")
b.claim["cases"][0]["id"] = "run-with-input-7"
b.evidence(theorem="O3.count_five", cases=("run-with-input-7",))
show("a theorem about input 5 for a case the operator labels input 7", b)
