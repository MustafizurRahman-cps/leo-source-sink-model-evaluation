from __future__ import annotations

import json
from math import isclose

from leo_sourcesink.evaluation import baseline_predictions, evaluate_period


def test_persistence_and_source_only_baselines(dataset) -> None:
    rows = baseline_predictions(dataset, period="holdout", mode="one_step")
    persistence = next(row for row in rows if row["model_id"] == "persistence")
    source = next(row for row in rows if row["model_id"] == "source_only")
    assert persistence["predicted_closing_count"] == persistence["predicted_opening_count"]
    assert source["predicted_closing_count"] == source["predicted_opening_count"] + source["insertion_count"]


def test_expected_headline_metrics(package_root, dataset, pooled_result) -> None:
    expected = json.loads((package_root / "reference_results" / "expected_results.json").read_text(encoding="utf-8"))
    q_value = float(pooled_result["summary"]["best_q"])
    holdout = evaluate_period(dataset, q_value, period="holdout")
    actual = next(
        row for row in holdout["overall_metrics"]
        if row["prediction_mode"] == "one_step" and row["model_id"] == "pooled_exit_model"
    )
    reference = expected["holdout"]["one_step__pooled_exit_model"]
    assert isclose(q_value, expected["pooled_calibration"]["pooled_q"], rel_tol=0.0, abs_tol=1.0e-12)
    assert isclose(actual["shell_balanced_normalized_mae"], reference["shell_balanced_normalized_mae"], rel_tol=0.0, abs_tol=1.0e-10)
    assert isclose(actual["exact_total_rmse_count"], reference["exact_total_rmse_count"], rel_tol=0.0, abs_tol=1.0e-10)


def test_deterministic_pooled_calibration(dataset, model_config, pooled_result) -> None:
    from leo_sourcesink.calibration import pooled_calibration

    repeated = pooled_calibration(dataset, model_config)
    assert repeated["summary"]["best_q"] == pooled_result["summary"]["best_q"]
    assert repeated["summary"]["best_objective"] == pooled_result["summary"]["best_objective"]
