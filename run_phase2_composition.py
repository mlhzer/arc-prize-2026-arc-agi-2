"""Package entry point for the Phase-2 compositional grid-program experiment.

This inserts the repository ``src`` directory, not ``src/arc_solver``, so the
standard-library ``types`` module stays visible.
"""

from __future__ import annotations

import sys
from pathlib import Path


sys.path.insert(0, str(Path(__file__).resolve().parent / "src"))

from arc_solver.phase2_composition_run import main


if __name__ == "__main__":
    raise SystemExit(main())
