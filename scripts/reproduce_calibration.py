"""Reproduce calibration and diagnostic tables through the authoritative path."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from leo_sourcesink.pipeline import run_reproduction


if __name__ == "__main__":
    run_reproduction(ROOT, generate_publication_figures=False)
    print("CALIBRATION REPRODUCTION COMPLETE")
