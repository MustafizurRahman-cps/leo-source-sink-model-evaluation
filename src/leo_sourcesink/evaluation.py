"""Out-of-sample predictions, baselines, metrics, and failure diagnostics."""

from __future__ import annotations

from collections import defaultdict
from math import sqrt
from statistics import median

from .calibration import Dataset
from .model import annual_transition


POOLED_MODEL_ID = "pooled_exit_model"
SOURCE_ONLY_ID = "source_only"
PERSISTENCE_ID = "persistence"


def _period_years(dataset: Dataset, period: str) -> tuple[int, ...]:
    mapping = {
        "holdout": dataset.holdout_years,
        "structural_stress": dataset.stress_years,
    }
    if period not in mapping:
        raise ValueError(f"unknown evaluation period: {period}")
    return mapping[period]


def model_predictions(
    dataset: Dataset,
    q_value: float,
    *,
    period: str,
    mode: str,
    exposure_weight: float = 0.5,
) -> list[dict[str, object]]:
    years = _period_years(dataset, period)
    if mode not in {"one_step", "recursive"}:
        raise ValueError("prediction mode must be one_step or recursive")
    recursive_opening = tuple(
        dataset.history.presence[(years[0] - 1, shell_id)]
        for shell_id in dataset.shell_ids
    )
    rows: list[dict[str, object]] = []
    for year in years:
        observed_opening = tuple(
            dataset.history.presence[(year - 1, shell_id)]
            for shell_id in dataset.shell_ids
        )
        opening = observed_opening if mode == "one_step" else recursive_opening
        inserted = tuple(
            dataset.history.insertions[(year, shell_id)]
            for shell_id in dataset.shell_ids
        )
        transition = annual_transition(
            opening,
            inserted,
            q_value,
            exposure_weight=exposure_weight,
        )
        for index, shell_id in enumerate(dataset.shell_ids):
            observed = dataset.history.presence[(year, shell_id)]
            predicted = transition.closing_count[index]
            residual = predicted - observed
            rows.append(
                {
                    "period": period,
                    "prediction_mode": mode,
                    "model_id": POOLED_MODEL_ID,
                    "opening_year": year - 1,
                    "event_year": year,
                    "shell_id": shell_id,
                    "observed_opening_count": observed_opening[index],
                    "predicted_opening_count": opening[index],
                    "insertion_count": inserted[index],
                    "exposure_count": transition.exposure_count[index],
                    "exit_count": transition.exit_count[index],
                    "predicted_closing_count": predicted,
                    "observed_closing_count": observed,
                    "residual_count": residual,
                    "absolute_residual_count": abs(residual),
                    "shell_scale_count": dataset.shell_scales[index],
                    "ledger_residual_count": transition.ledger_residual_count[index],
                }
            )
        recursive_opening = transition.closing_count
    return rows


def baseline_predictions(
    dataset: Dataset,
    *,
    period: str,
    mode: str,
) -> list[dict[str, object]]:
    years = _period_years(dataset, period)
    if mode not in {"one_step", "recursive"}:
        raise ValueError("prediction mode must be one_step or recursive")
    output: list[dict[str, object]] = []
    for baseline_id in (SOURCE_ONLY_ID, PERSISTENCE_ID):
        recursive_opening = {
            shell_id: dataset.history.presence[(years[0] - 1, shell_id)]
            for shell_id in dataset.shell_ids
        }
        for year in years:
            for shell_index, shell_id in enumerate(dataset.shell_ids):
                observed_opening = dataset.history.presence[(year - 1, shell_id)]
                opening = observed_opening if mode == "one_step" else recursive_opening[shell_id]
                inserted = dataset.history.insertions[(year, shell_id)]
                predicted = opening + inserted if baseline_id == SOURCE_ONLY_ID else opening
                observed = dataset.history.presence[(year, shell_id)]
                residual = predicted - observed
                output.append(
                    {
                        "period": period,
                        "prediction_mode": mode,
                        "model_id": baseline_id,
                        "opening_year": year - 1,
                        "event_year": year,
                        "shell_id": shell_id,
                        "observed_opening_count": observed_opening,
                        "predicted_opening_count": opening,
                        "insertion_count": inserted,
                        "predicted_closing_count": predicted,
                        "observed_closing_count": observed,
                        "residual_count": residual,
                        "absolute_residual_count": abs(residual),
                        "shell_scale_count": dataset.shell_scales[shell_index],
                    }
                )
                if mode == "recursive":
                    recursive_opening[shell_id] = predicted
    return output


def _mean(values: list[float]) -> float:
    if not values:
        raise ValueError("metric input cannot be empty")
    return sum(values) / len(values)


def overall_metrics(rows: list[dict[str, object]]) -> dict[str, object]:
    shell_groups: dict[str, list[dict[str, object]]] = defaultdict(list)
    year_groups: dict[int, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        shell_groups[str(row["shell_id"])].append(row)
        year_groups[int(row["event_year"])].append(row)
    residuals = [float(row["residual_count"]) for row in rows]
    absolute = [abs(value) for value in residuals]
    shell_nmae: list[float] = []
    shell_nrmse: list[float] = []
    for group in shell_groups.values():
        scale = float(group[0]["shell_scale_count"])
        values = [float(row["residual_count"]) for row in group]
        shell_nmae.append(_mean([abs(value) for value in values]) / scale)
        shell_nrmse.append(sqrt(_mean([value * value for value in values])) / scale)
    aggregate = [
        sum(float(row["residual_count"]) for row in year_groups[year])
        for year in sorted(year_groups)
    ]
    observed_weights = [float(row["observed_closing_count"]) for row in rows]
    total_weight = sum(observed_weights)
    smape = [
        200.0 * abs(float(row["residual_count"]))
        / max(
            abs(float(row["observed_closing_count"]))
            + abs(float(row["predicted_closing_count"])),
            1.0,
        )
        for row in rows
    ]
    mape = [
        100.0 * abs(float(row["residual_count"])) / abs(float(row["observed_closing_count"]))
        for row in rows
        if float(row["observed_closing_count"]) != 0.0
    ]
    return {
        "sample_count": len(rows),
        "year_count": len(year_groups),
        "shell_count": len(shell_groups),
        "mae_count": _mean(absolute),
        "rmse_count": sqrt(_mean([value * value for value in residuals])),
        "median_absolute_error_count": median(absolute),
        "shell_balanced_normalized_mae": _mean(shell_nmae),
        "shell_balanced_normalized_rmse": _mean(shell_nrmse),
        "exact_total_rmse_count": sqrt(_mean([value * value for value in aggregate])),
        "total_series_bias_count": _mean(aggregate),
        "count_weighted_mae_count": sum(
            weight * abs(float(row["residual_count"]))
            for weight, row in zip(observed_weights, rows, strict=True)
        ) / total_weight,
        "count_weighted_rmse_count": sqrt(
            sum(
                weight * float(row["residual_count"]) ** 2
                for weight, row in zip(observed_weights, rows, strict=True)
            ) / total_weight
        ),
        "smape_percent": _mean(smape),
        "mape_percent_defined_only": _mean(mape) if mape else None,
        "mape_defined_count": len(mape),
        "underprediction_count": sum(value < 0.0 for value in residuals),
        "overprediction_count": sum(value > 0.0 for value in residuals),
        "exact_prediction_count": sum(value == 0.0 for value in residuals),
    }


def shell_metrics(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    groups: dict[str, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[str(row["shell_id"])].append(row)
    output: list[dict[str, object]] = []
    for shell_id, group in groups.items():
        residuals = [float(row["residual_count"]) for row in group]
        scale = float(group[0]["shell_scale_count"])
        mae = _mean([abs(value) for value in residuals])
        rmse = sqrt(_mean([value * value for value in residuals]))
        output.append(
            {
                "shell_id": shell_id,
                "sample_count": len(group),
                "mae_count": mae,
                "rmse_count": rmse,
                "bias_count": _mean(residuals),
                "normalized_mae": mae / scale,
                "normalized_rmse": rmse / scale,
            }
        )
    return output


def year_metrics(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    groups: dict[int, list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[int(row["event_year"])].append(row)
    output: list[dict[str, object]] = []
    for year in sorted(groups):
        group = groups[year]
        residuals = [float(row["residual_count"]) for row in group]
        observed = sum(float(row["observed_closing_count"]) for row in group)
        predicted = sum(float(row["predicted_closing_count"]) for row in group)
        output.append(
            {
                "event_year": year,
                "sample_count": len(group),
                "observed_total_count": observed,
                "predicted_total_count": predicted,
                "aggregate_residual_count": predicted - observed,
                "aggregate_absolute_error_count": abs(predicted - observed),
                "shell_mae_count": _mean([abs(value) for value in residuals]),
                "shell_rmse_count": sqrt(_mean([value * value for value in residuals])),
            }
        )
    return output


def evaluate_period(dataset: Dataset, q_value: float, *, period: str) -> dict[str, object]:
    predictions: dict[str, list[dict[str, object]]] = {}
    metrics: list[dict[str, object]] = []
    shells: list[dict[str, object]] = []
    years: list[dict[str, object]] = []
    for mode in ("one_step", "recursive"):
        model_rows = model_predictions(dataset, q_value, period=period, mode=mode)
        baseline_rows = baseline_predictions(dataset, period=period, mode=mode)
        predictions[f"model_{mode}"] = model_rows
        predictions[f"baselines_{mode}"] = baseline_rows
        groups = {POOLED_MODEL_ID: model_rows}
        for baseline_id in (SOURCE_ONLY_ID, PERSISTENCE_ID):
            groups[baseline_id] = [row for row in baseline_rows if row["model_id"] == baseline_id]
        for model_id, group in groups.items():
            metric = overall_metrics(group)
            metrics.append({"period": period, "prediction_mode": mode, "model_id": model_id, **metric})
            shells.extend(
                {"period": period, "prediction_mode": mode, "model_id": model_id, **row}
                for row in shell_metrics(group)
            )
            years.extend(
                {"period": period, "prediction_mode": mode, "model_id": model_id, **row}
                for row in year_metrics(group)
            )
    comparisons: list[dict[str, object]] = []
    by_key = {(str(row["prediction_mode"]), str(row["model_id"])): row for row in metrics}
    for mode in ("one_step", "recursive"):
        selected = by_key[(mode, POOLED_MODEL_ID)]
        for baseline_id in (SOURCE_ONLY_ID, PERSISTENCE_ID):
            baseline = by_key[(mode, baseline_id)]
            comparisons.append(
                {
                    "period": period,
                    "prediction_mode": mode,
                    "model_id": POOLED_MODEL_ID,
                    "baseline_id": baseline_id,
                    "model_shell_balanced_normalized_mae": selected["shell_balanced_normalized_mae"],
                    "baseline_shell_balanced_normalized_mae": baseline["shell_balanced_normalized_mae"],
                    "nmae_improvement_fraction": 1.0 - float(selected["shell_balanced_normalized_mae"]) / float(baseline["shell_balanced_normalized_mae"]),
                    "model_exact_total_rmse_count": selected["exact_total_rmse_count"],
                    "baseline_exact_total_rmse_count": baseline["exact_total_rmse_count"],
                    "total_rmse_improvement_fraction": 1.0 - float(selected["exact_total_rmse_count"]) / float(baseline["exact_total_rmse_count"]),
                    "model_total_series_bias_count": selected["total_series_bias_count"],
                    "baseline_total_series_bias_count": baseline["total_series_bias_count"],
                    "absolute_bias_improved": abs(float(selected["total_series_bias_count"])) < abs(float(baseline["total_series_bias_count"])),
                }
            )
    return {
        "predictions": predictions,
        "overall_metrics": metrics,
        "shell_metrics": shells,
        "year_metrics": years,
        "comparisons": comparisons,
    }


def q_contour_sensitivity(
    dataset: Dataset,
    *,
    period: str,
    q_cases: dict[str, float],
) -> list[dict[str, object]]:
    predictions = {
        (case, mode): model_predictions(dataset, q_value, period=period, mode=mode)
        for case, q_value in q_cases.items()
        for mode in ("one_step", "recursive")
    }
    output: list[dict[str, object]] = []
    for mode in ("one_step", "recursive"):
        best = predictions[("calibrated_best", mode)]
        for index, best_row in enumerate(best):
            values = {
                case: float(predictions[(case, mode)][index]["predicted_closing_count"])
                for case in q_cases
            }
            output.append(
                {
                    "period": period,
                    "prediction_mode": mode,
                    "event_year": best_row["event_year"],
                    "shell_id": best_row["shell_id"],
                    "observed_closing_count": best_row["observed_closing_count"],
                    "lower_contour_q": q_cases["lower_contour"],
                    "calibrated_best_q": q_cases["calibrated_best"],
                    "upper_contour_q": q_cases["upper_contour"],
                    "lower_contour_prediction": values["lower_contour"],
                    "calibrated_best_prediction": values["calibrated_best"],
                    "upper_contour_prediction": values["upper_contour"],
                    "prediction_envelope_min": min(values.values()),
                    "prediction_envelope_max": max(values.values()),
                    "interpretation": "practical-identifiability sensitivity; not probabilistic uncertainty",
                }
            )
    return output


def residual_diagnostics(rows: list[dict[str, object]]) -> list[dict[str, object]]:
    groups: dict[tuple[str, str], list[dict[str, object]]] = defaultdict(list)
    for row in rows:
        groups[(str(row["period"]), str(row["prediction_mode"]))].append(row)
    output: list[dict[str, object]] = []
    for (period, mode), group in sorted(groups.items()):
        residuals = [float(row["residual_count"]) for row in group]
        standardized = [float(row["residual_count"]) / float(row["shell_scale_count"]) for row in group]
        output.extend(
            (
                {"period": period, "prediction_mode": mode, "diagnostic": "mean_residual_count", "value": _mean(residuals)},
                {"period": period, "prediction_mode": mode, "diagnostic": "median_residual_count", "value": median(residuals)},
                {"period": period, "prediction_mode": mode, "diagnostic": "maximum_absolute_standardized_residual", "value": max(abs(value) for value in standardized)},
            )
        )
    return output


def failure_summaries(dataset: Dataset, holdout: dict[str, object], stress: dict[str, object]) -> tuple[list[dict[str, object]], list[dict[str, object]]]:
    holdout_shell = {
        str(row["shell_id"]): row
        for row in holdout["shell_metrics"]
        if row["prediction_mode"] == "one_step" and row["model_id"] == POOLED_MODEL_ID
    }
    stress_shell = {
        str(row["shell_id"]): row
        for row in stress["shell_metrics"]
        if row["prediction_mode"] == "one_step" and row["model_id"] == POOLED_MODEL_ID
    }
    shell_rows: list[dict[str, object]] = []
    for shell_id in dataset.shell_ids:
        lower, upper = (int(value) for value in shell_id.split("_")[-2:])
        h_predictions = holdout["predictions"]["model_one_step"]
        s_predictions = stress["predictions"]["model_one_step"]
        h_group = [row for row in h_predictions if row["shell_id"] == shell_id]
        s_group = [row for row in s_predictions if row["shell_id"] == shell_id]
        shell_rows.append(
            {
                "shell_id": shell_id,
                "shell_lower_km": lower,
                "shell_upper_km": upper,
                "holdout_bias_count": holdout_shell[shell_id]["bias_count"],
                "holdout_mae_count": holdout_shell[shell_id]["mae_count"],
                "holdout_nmae": holdout_shell[shell_id]["normalized_mae"],
                "holdout_under_rows": sum(float(row["residual_count"]) < 0.0 for row in h_group),
                "holdout_over_rows": sum(float(row["residual_count"]) > 0.0 for row in h_group),
                "holdout_recorded_exit_total": sum(dataset.history.recorded_exits[(year, shell_id)] for year in dataset.holdout_years),
                "holdout_zero_exit_rows": sum(dataset.history.recorded_exits[(year, shell_id)] == 0.0 for year in dataset.holdout_years),
                "stress_bias_count": stress_shell[shell_id]["bias_count"],
                "stress_mae_count": stress_shell[shell_id]["mae_count"],
                "stress_nmae": stress_shell[shell_id]["normalized_mae"],
                "stress_under_rows": sum(float(row["residual_count"]) < 0.0 for row in s_group),
                "stress_over_rows": sum(float(row["residual_count"]) > 0.0 for row in s_group),
                "stress_recorded_exit_total": sum(dataset.history.recorded_exits[(year, shell_id)] for year in dataset.stress_years),
                "stress_zero_exit_rows": sum(dataset.history.recorded_exits[(year, shell_id)] == 0.0 for year in dataset.stress_years),
            }
        )
    temporal_rows: list[dict[str, object]] = []
    for period, evaluation in (("holdout", holdout), ("structural_stress", stress)):
        model_years = {
            int(row["event_year"]): row
            for row in evaluation["year_metrics"]
            if row["prediction_mode"] == "one_step" and row["model_id"] == POOLED_MODEL_ID
        }
        source_years = {
            int(row["event_year"]): row
            for row in evaluation["year_metrics"]
            if row["prediction_mode"] == "one_step" and row["model_id"] == SOURCE_ONLY_ID
        }
        recursive_years = {
            int(row["event_year"]): row
            for row in evaluation["year_metrics"]
            if row["prediction_mode"] == "recursive" and row["model_id"] == POOLED_MODEL_ID
        }
        shell_years = [
            row
            for row in evaluation["shell_metrics"]
            if row["prediction_mode"] == "one_step" and row["model_id"] == POOLED_MODEL_ID
        ]
        prediction_rows = evaluation["predictions"]["model_one_step"]
        source_rows = [
            row for row in evaluation["predictions"]["baselines_one_step"]
            if row["model_id"] == SOURCE_ONLY_ID
        ]
        for year in sorted(model_years):
            year_model = [row for row in prediction_rows if int(row["event_year"]) == year]
            year_source = [row for row in source_rows if int(row["event_year"]) == year]
            shell_nmae = _mean([
                abs(float(row["residual_count"])) / float(row["shell_scale_count"])
                for row in year_model
            ])
            source_nmae = _mean([
                abs(float(row["residual_count"])) / float(row["shell_scale_count"])
                for row in year_source
            ])
            temporal_rows.append(
                {
                    "period": period,
                    "event_year": year,
                    "model_aggregate_residual_count": model_years[year]["aggregate_residual_count"],
                    "model_shell_nmae": shell_nmae,
                    "model_underprediction_shells": sum(float(row["residual_count"]) < 0.0 for row in year_model),
                    "model_overprediction_shells": sum(float(row["residual_count"]) > 0.0 for row in year_model),
                    "source_only_aggregate_residual_count": source_years[year]["aggregate_residual_count"],
                    "source_only_shell_nmae": source_nmae,
                    "realized_insertions_count": sum(float(row["insertion_count"]) for row in year_model),
                    "recursive_model_aggregate_residual_count": recursive_years[year]["aggregate_residual_count"],
                }
            )
    return shell_rows, temporal_rows
