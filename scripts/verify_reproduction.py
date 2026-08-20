"""Verify an existing reproduction against authoritative expected results."""

from __future__ import annotations

import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from leo_sourcesink.io import write_json
from leo_sourcesink.verification import verify_results


if __name__ == "__main__":
    result = verify_results(ROOT, ROOT / "reproduced_results" / "headline_results.json")
    write_json(ROOT / "reproduced_results" / "verification.json", result)
    if result["passed"]:
        print("REPRODUCTION PASS")
    else:
        for failure in result["failures"]:
            print(f"VERIFICATION ERROR: {failure}")
        print("REPRODUCTION FAILED")
        raise SystemExit(1)
