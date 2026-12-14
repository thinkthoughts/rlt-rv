"""RLT-RV-004 synthetic harness: run one registered case against one subject tree.

    python3 -I -B harness/run_case.py case.json

Runs inside the sandbox with the subject tree at ./subject (read-only). It
prints exactly one rlt-rv/harness-result/v1 line. An exception raised by the
subject is an observation ({"raises": NAME}); anything that stops this harness
from printing its line is an execution error, classified by rlt-rv.
"""

import json
import sys
import time

SCHEMA = "rlt-rv/harness-result/v1"


def main(case_path: str) -> None:
    with open(case_path, encoding="utf-8") as fh:
        case = json.load(fh)
    inp = case["input"]
    call = inp["call"]
    # Execution controls exercise the runner's error classification.
    if call == "control:hang":
        time.sleep(3600)
    if call == "control:crash":
        sys.exit(3)
    sys.path.insert(0, "subject")
    import wheel30  # noqa: E402  (the subject under test)

    fn = {"spokes": wheel30.spokes, "residue": wheel30.residue, "is_spoke": wheel30.is_spoke}[call]
    try:
        observed = {"returns": fn(*inp.get("args", []))}
    except Exception as exc:  # the subject's behaviour, not a harness failure
        observed = {"raises": type(exc).__name__}
    print(json.dumps({"schema": SCHEMA, "observed": observed}, sort_keys=True))


if __name__ == "__main__":
    main(sys.argv[1])
