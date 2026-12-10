"""python -m rlt_rv.formal generate DIR | check DIR

generate  write the proof files and manifest.json (deterministic; untrusted generator)
check     run the pinned RLT kernel on them and write DIR/kernel-check.json;
          exit 0 only if every theorem is an unconditional ACCEPT of its stated goal
"""

import json
import sys
from pathlib import Path

from . import generate, kernel_check


def main(argv: list[str]) -> int:
    if len(argv) != 2 or argv[0] not in ("generate", "check"):
        print(__doc__, file=sys.stderr)
        return 2
    d = Path(argv[1])
    if argv[0] == "generate":
        m = generate(d)
        print(f"wrote {len(m['theorems'])} proof files and manifest.json to {d}")
        return 0
    try:
        res = kernel_check(d)
    except RuntimeError as exc:
        print(f"kernel check: {exc}", file=sys.stderr)
        return 2
    (d / "kernel-check.json").write_text(json.dumps(res, indent=2, sort_keys=True, ensure_ascii=False) + "\n",
                                         encoding="utf-8", newline="\n")
    for tid, r in sorted(res["results"].items()):
        print(f"{tid:42} {r['verdict']:8} steps {r['steps']:>4}  axioms {r['axioms_used'] or '-'}")
    print(f"RLT {res['rlt_commit'][:12]}: {'all accepted' if res['all_accepted'] else 'NOT all accepted'}")
    return 0 if res["all_accepted"] else 1


if __name__ == "__main__":
    sys.exit(main(sys.argv[1:]))
