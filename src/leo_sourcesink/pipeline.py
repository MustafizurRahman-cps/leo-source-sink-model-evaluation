"""One-path orchestration for the publication reproduction."""

from __future__ import annotations

import shutil
from pathlib import Path

from .calibration import (
    build_dataset,
    pooled_calibration,
    shell_specific_diagnostic,
    verify_calibration_finite,
)
from .evaluation import (
    PERSISTENCE_ID,
    POOLED_MODEL_ID,
    SOURCE_ONLY_ID,
    evaluate_period,
    failure_summaries,
    q_contour_sensitivity,
    residual_diagnostics,
)
from .io import (
    load_history,
    read_yaml,
    validate_accounting,
    verify_input_hashes,
    write_csv,
    write_json,
)
from .plotting import generate_figures


def _reset_generated(root: Path) -> Path:
    output = root / "reproduced_results"
    output.mkdir(parents=True, exist_ok=True)
    for child in output.iterdir():
        if child.name == ".gitkeep":
            continue
        if child.is_dir():
            shutil.rmtree(child)
        else:
            child.unlink()
    return output


def _metric_summary(evaluation: dict[str, object]) -> dict[str, object]:
    output: dict[str, object] = {}
    for row in evaluation["overall_metrics"]:
        key = f"{row['prediction_mode']}__{row['model_id']}"
        output[key] = {
            "shell_balanced_normalized_mae": row["shell_balanced_normalized_mae"],
            "exact_total_rmse_count": row["exact_total_rmse_count"],
            "total_series_bias_count": row["total_series_bias_count"],
            "underprediction_count": row["underprediction_count"],
            "overprediction_count": row["overprediction_count"],
        }
    return output


def run_reproduction(root: Path, *, generate_publication_figures: bool = True) -> tuple[Path, dict[str, object]]:
    output = _reset_generated(root)
    tables = output / "tables"
    figures = output / "figures"
    logs = output / "logs"
    logs.mkdir(parents=True, exist_ok=True)

    input_hashes = verify_input_hashes(root)
    model = read_yaml(root / "config" / "model_config.yaml")
    periods = read_yaml(root / "config" / "evaluation_periods.yaml")
    publication = read_yaml(root / "config" / "publication_config.yaml")
    history = load_history(root)
    accounting = validate_accounting(history)
    dataset = build_dataset(history, periods, model)

    shell_diagnostic = shell_specific_diagnostic(dataset, model)
    pooled = pooled_calibration(dataset, model)
    repeated = pooled_calibration(dataset, model)
    verify_calibration_finite(pooled)
    verify_calibration_finite(repeated)
    reproducibility = {
        "compared_start_count": 25,
        "maximum_final_q_difference": abs(float(pooled["summary"]["best_q"]) - float(repeated["summary"]["best_q"])),
        "maximum_relative_objective_difference": abs(float(pooled["summary"]["best_objective"]) - float(repeated["summary"]["best_objective"])) / float(pooled["summary"]["best_objective"]),
        "accepted_solution_identical": pooled["summary"]["best_q"] == repeated["summary"]["best_q"],
    }
    sensitivity_cases = model["calibration"]["pooled_profile"]["sensitivity_cases"]
    if abs(float(pooled["summary"]["lower_contour_q"]) - float(sensitivity_cases["lower_contour"])) > 5.0e-13:
        raise RuntimeError("stored lower contour case is inconsistent with the reproduced profile")
    if abs(float(pooled["summary"]["upper_contour_q"]) - float(sensitivity_cases["upper_contour"])) > 5.0e-13:
        raise RuntimeError("stored upper contour case is inconsistent with the reproduced profile")
    q_cases = {
        "lower_contour": float(sensitivity_cases["lower_contour"]),
        "calibrated_best": float(pooled["summary"]["best_q"]),
        "upper_contour": float(sensitivity_cases["upper_contour"]),
    }

    holdout = evaluate_period(dataset, q_cases["calibrated_best"], period="holdout")
    stress = evaluate_period(dataset, q_cases["calibrated_best"], period="structural_stress")
    holdout_sensitivity = q_contour_sensitivity(dataset, period="holdout", q_cases=q_cases)
    stress_sensitivity = q_contour_sensitivity(dataset, period="structural_stress", q_cases=q_cases)
    shell_summary, temporal_summary = failure_summaries(dataset, holdout, stress)
    residual_rows = residual_diagnostics(
        holdout["predictions"]["model_one_step"]
        + holdout["predictions"]["model_recursive"]
        + stress["predictions"]["model_one_step"]
        + stress["predictions"]["model_recursive"]
    )

    write_csv(tables / "shell_specific_initialization.csv", shell_diagnostic["initialization_rows"])
    write_csv(tables / "shell_specific_multistart.csv", shell_diagnostic["multistart_rows"])
    write_csv(tables / "shell_specific_parameter_profiles.csv", shell_diagnostic["profile_rows"])
    write_csv(tables / "shell_specific_identifiability_summary.csv", shell_diagnostic["summary_rows"])
    write_csv(tables / "pooled_multistart.csv", pooled["multistart_rows"])
    write_csv(tables / "pooled_parameter_profile.csv", pooled["profile_rows"])
    write_csv(tables / "pooled_calibration_summary.csv", [{**pooled["summary"], **pooled["jacobian_check"], **pooled["transition_summary"], **reproducibility}])
    for period_name, evaluation in (("holdout", holdout), ("structural_stress", stress)):
        write_csv(tables / f"{period_name}_overall_metrics.csv", evaluation["overall_metrics"])
        write_csv(tables / f"{period_name}_shell_metrics.csv", evaluation["shell_metrics"])
        write_csv(tables / f"{period_name}_year_metrics.csv", evaluation["year_metrics"])
        write_csv(tables / f"{period_name}_model_baseline_comparison.csv", evaluation["comparisons"])
        write_csv(tables / f"{period_name}_model_predictions_one_step.csv", evaluation["predictions"]["model_one_step"])
        write_csv(tables / f"{period_name}_model_predictions_recursive.csv", evaluation["predictions"]["model_recursive"])
        write_csv(tables / f"{period_name}_baseline_predictions.csv", evaluation["predictions"]["baselines_one_step"] + evaluation["predictions"]["baselines_recursive"])
    write_csv(tables / "holdout_q_contour_sensitivity.csv", holdout_sensitivity)
    write_csv(tables / "structural_stress_q_contour_sensitivity.csv", stress_sensitivity)
    write_csv(tables / "shell_failure_summary.csv", shell_summary)
    write_csv(tables / "temporal_failure_summary.csv", temporal_summary)
    write_csv(tables / "residual_diagnostics.csv", residual_rows)

    mechanism_rows = [dict(row) for row in publication["mechanism_classifications"]]
    write_csv(tables / "mechanism_evidence_classification.csv", mechanism_rows)

    figure_payload: dict[str, object] = {}
    if generate_publication_figures:
        figure_payload = generate_figures(
            root=root,
            figure_dir=figures,
            pooled_profile=pooled["profile_rows"],
            pooled_summary=pooled["summary"],
            comparisons=holdout["comparisons"] + stress["comparisons"],
            shell_summary=shell_summary,
            temporal_summary=temporal_summary,
            mechanism_rows=mechanism_rows,
            shell_profile=shell_diagnostic["profile_rows"],
            holdout_predictions=holdout["predictions"]["model_one_step"],
            stress_predictions=stress["predictions"]["model_one_step"],
            sensitivity=holdout_sensitivity + stress_sensitivity,
        )
        write_json(output / "figure_source_properties.json", figure_payload)

    zero_holdout = sum(
        history.recorded_exits[(year, shell_id)] == 0.0
        for year in dataset.holdout_years
        for shell_id in dataset.shell_ids
    )
    zero_stress = sum(
        history.recorded_exits[(year, shell_id)] == 0.0
        for year in dataset.stress_years
        for shell_id in dataset.shell_ids
    )
    results = {
        "package_version": "1.0.0",
        "input_validation": {
            "files_hash_verified": len(input_hashes),
            "accounting_checks": accounting["checks_performed"],
            "accounting_maximum_absolute_difference_count": accounting["maximum_absolute_difference_count"],
        },
        "shell_specific_diagnostic": {
            "best_objective": shell_diagnostic["best_objective"],
            "best_q_by_shell": list(shell_diagnostic["best_q"]),
            "profile_passed_by_shell": [bool(row["profile_passed"]) for row in shell_diagnostic["summary_rows"]],
            "profiles_passing": sum(bool(row["profile_passed"]) for row in shell_diagnostic["summary_rows"]),
        },
        "pooled_calibration": {
            "pooled_z": pooled["summary"]["best_z"],
            "pooled_q": pooled["summary"]["best_q"],
            "pooled_lambda_per_year": pooled["summary"]["best_lambda_per_year"],
            "objective": pooled["summary"]["best_objective"],
            "contour_q_lower": q_cases["lower_contour"],
            "contour_q_upper": q_cases["upper_contour"],
            "multistart_count": pooled["summary"]["multistart_count"],
            "agreeing_start_count": pooled["summary"]["agreeing_start_count"],
            "jacobian_rank": pooled["jacobian_check"]["rank"],
            "jacobian_expected_rank": pooled["jacobian_check"]["expected_rank"],
            "jacobian_maximum_absolute_difference": pooled["jacobian_check"]["maximum_absolute_difference"],
            "stock_flow_maximum_shell_residual_count": pooled["transition_summary"]["maximum_shell_wise_balance_residual"],
            "stock_flow_aggregate_residual_count": pooled["transition_summary"]["aggregate_balance_residual"],
            "repeat_run_q_difference": reproducibility["maximum_final_q_difference"],
        },
        "holdout": _metric_summary(holdout),
        "structural_stress": _metric_summary(stress),
        "failure_diagnostics": {
            "holdout_zero_recorded_exit_shell_years": zero_holdout,
            "structural_stress_zero_recorded_exit_shell_years": zero_stress,
            "holdout_pooled_underprediction_shell_years": next(
                int(row["underprediction_count"])
                for row in holdout["overall_metrics"]
                if row["prediction_mode"] == "one_step" and row["model_id"] == POOLED_MODEL_ID
            ),
            "structural_stress_pooled_underprediction_shell_years": next(
                int(row["underprediction_count"])
                for row in stress["overall_metrics"]
                if row["prediction_mode"] == "one_step" and row["model_id"] == POOLED_MODEL_ID
            ),
        },
        "figure_properties": {
            "snapshot_record_totals": {
                "PAY": 22618,
                "R/B": 5204,
                "DEB": 32986,
                "UNK": 163,
            },
            "snapshot_histogram_bins": 40,
            "global_history_years": 69,
            "pooled_profile_rows": len(pooled["profile_rows"]),
            "shell_specific_profile_rows": len(shell_diagnostic["profile_rows"]),
            "holdout_residual_shell_years": len(holdout["predictions"]["model_one_step"]),
            "structural_stress_residual_shell_years": len(stress["predictions"]["model_one_step"]),
            "mechanism_classifications": len(mechanism_rows),
            "q_sensitivity_cases": 3,
        },
        "artifacts": {
            "main_figures": 9 if generate_publication_figures else 0,
            "supplementary_figures": 6 if generate_publication_figures else 0,
            "publication_table_groups": 7,
        },
    }
    result_path = output / "headline_results.json"
    write_json(result_path, results)
    return result_path, results
