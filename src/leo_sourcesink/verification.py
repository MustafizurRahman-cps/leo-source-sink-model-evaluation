"""Machine comparison against authoritative publication results."""

from __future__ import annotations

import json
from math import isclose
from pathlib import Path
from typing import Any


def _tolerance(path: str) -> tuple[float, float]:
    if "shell_specific_diagnostic.best_q_by_shell" in path:
        return 0.0, 1.0e-6
    if "jacobian_maximum_absolute_difference" in path:
        return 0.0, 1.0e-8
    if any(token in path for token in ("pooled_q", "pooled_z", "objective", "contour_q", "stock_flow")):
        return 0.0, 1.0e-12
    return 0.0, 1.0e-10


def _compare(expected: Any, actual: Any, path: str, failures: list[str]) -> None:
    if isinstance(expected, dict):
        if not isinstance(actual, dict):
            failures.append(f"{path}: expected mapping")
            return
        for key, value in expected.items():
            if key not in actual:
                failures.append(f"{path}.{key}: missing")
            else:
                _compare(value, actual[key], f"{path}.{key}", failures)
        return
    if isinstance(expected, list):
        if not isinstance(actual, list) or len(expected) != len(actual):
            failures.append(f"{path}: list shape differs")
            return
        for index, (left, right) in enumerate(zip(expected, actual, strict=True)):
            _compare(left, right, f"{path}[{index}]", failures)
        return
    if isinstance(expected, bool) or expected is None or isinstance(expected, str):
        if actual != expected:
            failures.append(f"{path}: {actual!r} != {expected!r}")
        return
    if isinstance(expected, int):
        if actual != expected:
            failures.append(f"{path}: {actual!r} != {expected!r}")
        return
    if isinstance(expected, float):
        try:
            actual_value = float(actual)
        except (TypeError, ValueError):
            failures.append(f"{path}: actual value is not numeric")
            return
        relative, absolute = _tolerance(path)
        if not isclose(actual_value, expected, rel_tol=relative, abs_tol=absolute):
            failures.append(
                f"{path}: {actual_value:.17g} != {expected:.17g} "
                f"(absolute tolerance {absolute:g})"
            )
        return
    if actual != expected:
        failures.append(f"{path}: unsupported value differs")


def verify_results(root: Path, actual_path: Path) -> dict[str, object]:
    expected_path = root / "reference_results" / "expected_results.json"
    expected = json.loads(expected_path.read_text(encoding="utf-8"))
    actual = json.loads(actual_path.read_text(encoding="utf-8"))
    failures: list[str] = []
    _compare(expected, actual, "results", failures)
    figure_dir = actual_path.parent / "figures"
    expected_figure_names = [f"main_figure_{index:02d}.pdf" for index in range(1, 10)] + [
        f"supplementary_figure_s{index:02d}.pdf" for index in range(1, 7)
    ]
    for name in expected_figure_names:
        path = figure_dir / name
        if not path.is_file() or path.stat().st_size < 1000:
            failures.append(f"figure missing or unexpectedly small: {name}")
        elif path.read_bytes()[:4] != b"%PDF":
            failures.append(f"figure is not a PDF: {name}")
    return {
        "passed": not failures,
        "failure_count": len(failures),
        "failures": failures,
        "expected_results": str(expected_path.relative_to(root)).replace("\\", "/"),
        "actual_results": str(actual_path.relative_to(root)).replace("\\", "/"),
        "figures_checked": len(expected_figure_names),
    }
