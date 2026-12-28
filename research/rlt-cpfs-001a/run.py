"""Entry point: python3 -I -B research/rlt-cpfs-001a/run.py COMMAND ...   (Python >= 3.10, standard library only)"""

import sys
from pathlib import Path

if sys.version_info < (3, 10):
    sys.exit("Python >= 3.10 required")
HERE = Path(__file__).resolve().parent
sys.dont_write_bytecode = True
sys.path[:0] = [str(HERE / "harness"), str(HERE.parents[1] / "src")]

from cpfs001a.__main__ import main  # noqa: E402

sys.exit(main())
