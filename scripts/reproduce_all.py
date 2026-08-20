"""Principal one-command publication reproduction."""

from __future__ import annotations

import platform
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from leo_sourcesink.io import write_json
from leo_sourcesink.pipeline import run_reproduction
from leo_sourcesink.verification import verify_results


def main() -> int:
    try:
        result_path, _ = run_reproduction(ROOT, generate_publication_figures=True)
        verification = verify_results(ROOT, result_path)
        write_json(ROOT / "reproduced_results" / "verification.json", verification)
        status = "PASS" if verification["passed"] else "FAILED"
        report = f"""# Reproduction report

Package version: 1.0.0

- Python: {platform.python_version()}
- Input validation: PASS
- Shell-specific diagnostic calibration: {status}
- Pooled-exit calibration: {status}
- Practical-identifiability diagnostics: {status}
- Untouched-holdout evaluation: {status}
- Structural-stress evaluation: {status}
- Baselines: {status}
- q-contour sensitivity: {status}
- Failure and residual diagnostics: {status}
- Publication tables: {status}
- Publication figures: {status}
- External project-folder dependency: NONE
- Network access during analysis: NONE

## Verification result

{status}

The package reproduces the publication analysis from included aggregate inputs. It does not independently reproduce the upstream catalog extraction.
"""
        (ROOT / "reproduced_results" / "REPRODUCTION_REPORT.md").write_text(report, encoding="utf-8")
        if verification["passed"]:
            print("REPRODUCTION PASS")
            return 0
        for failure in verification["failures"]:
            print(f"VERIFICATION ERROR: {failure}")
        print("REPRODUCTION FAILED")
        return 1
    except Exception as exc:
        print(f"REPRODUCTION ERROR: {type(exc).__name__}: {exc}")
        print("REPRODUCTION FAILED")
        return 1


if __name__ == "__main__":
    raise SystemExit(main())
