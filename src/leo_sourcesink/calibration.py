"""Shell-specific diagnostics and accepted pooled-exit calibration."""

from __future__ import annotations

from dataclasses import dataclass
from math import fsum, isfinite, sqrt
from statistics import median
from typing import Callable

import numpy as np
from scipy.optimize import least_squares
from scipy.stats import qmc

from .io import History
from .model import annual_rate, annual_transition, inverse_logistic, logistic


@dataclass(frozen=True)
class Dataset:
    shell_ids: tuple[str, ...]
    calibration_years: tuple[int, ...]
    holdout_years: tuple[int, ...]
    stress_years: tuple[int, ...]
    shell_scales: tuple[float, ...]
    history: History


def build_dataset(history: History, periods: dict, model: dict) -> Dataset:
    calibration = tuple(
        range(int(periods["calibration"]["start_year"]), int(periods["calibration"]["end_year"]) + 1)
    )
    holdout = tuple(
        range(int(periods["untouched_holdout"]["start_year"]), int(periods["untouched_holdout"]["end_year"]) + 1)
    )
    stress = tuple(
        range(int(periods["structural_stress"]["start_year"]), int(periods["structural_stress"]["end_year"]) + 1)
    )
    if calibration != tuple(range(2000, 2015)):
        raise ValueError("calibration period must be 2000-2014")
    if holdout != tuple(range(2015, 2020)) or stress != tuple(range(2020, 2026)):
        raise ValueError("evaluation periods differ from the publication protocol")
    floor = float(model["calibration"]["shell_scale_floor_count"])
    scales = tuple(
        max(
            fsum(history.presence[(year, shell_id)] for year in calibration)
            / len(calibration),
            floor,
        )
        for shell_id in history.shell_ids
    )
    return Dataset(history.shell_ids, calibration, holdout, stress, scales, history)


def _coordinate_arrays(dataset: Dataset, years: tuple[int, ...]) -> tuple[np.ndarray, ...]:
    opening: list[float] = []
    inserted: list[float] = []
    observed: list[float] = []
    scales: list[float] = []
    recorded: list[float] = []
    for shell_index, shell_id in enumerate(dataset.shell_ids):
        for year in years:
            opening.append(dataset.history.presence[(year - 1, shell_id)])
            inserted.append(dataset.history.insertions[(year, shell_id)])
            observed.append(dataset.history.presence[(year, shell_id)])
            scales.append(dataset.shell_scales[shell_index])
            recorded.append(dataset.history.recorded_exits[(year, shell_id)])
    return tuple(np.asarray(values, dtype=float) for values in (opening, inserted, observed, scales, recorded))


def _logistic_vector(z_values: np.ndarray) -> np.ndarray:
    return np.asarray([logistic(float(value)) for value in z_values], dtype=float)


def _shell_residuals(z_values: np.ndarray, dataset: Dataset, exposure_weight: float) -> np.ndarray:
    q_values = _logistic_vector(np.asarray(z_values, dtype=float))
    predictions: dict[tuple[str, int], float] = {}
    for year in dataset.calibration_years:
        opening = tuple(dataset.history.presence[(year - 1, shell_id)] for shell_id in dataset.shell_ids)
        inserted = tuple(dataset.history.insertions[(year, shell_id)] for shell_id in dataset.shell_ids)
        transition = annual_transition(opening, inserted, q_values, exposure_weight=exposure_weight)
        for index, shell_id in enumerate(dataset.shell_ids):
            predictions[(shell_id, year)] = transition.closing_count[index]
    weight = 1.0 / sqrt(len(dataset.shell_ids) * len(dataset.calibration_years))
    return np.asarray(
        [
            (
                predictions[(shell_id, year)]
                - dataset.history.presence[(year, shell_id)]
            )
            / dataset.shell_scales[shell_index]
            * weight
            for shell_index, shell_id in enumerate(dataset.shell_ids)
            for year in dataset.calibration_years
        ],
        dtype=float,
    )


def _shell_jacobian(z_values: np.ndarray, dataset: Dataset, exposure_weight: float) -> np.ndarray:
    q_values = _logistic_vector(np.asarray(z_values, dtype=float))
    matrix = np.zeros(
        (len(dataset.shell_ids) * len(dataset.calibration_years), len(dataset.shell_ids)),
        dtype=float,
    )
    weight = 1.0 / sqrt(len(dataset.shell_ids) * len(dataset.calibration_years))
    row = 0
    for shell_index, q_value in enumerate(q_values):
        derivative = q_value * (1.0 - q_value)
        shell_id = dataset.shell_ids[shell_index]
        for year in dataset.calibration_years:
            opening = dataset.history.presence[(year - 1, shell_id)]
            inserted = dataset.history.insertions[(year, shell_id)]
            matrix[row, shell_index] = (
                -(opening + exposure_weight * inserted)
                * derivative
                / dataset.shell_scales[shell_index]
                * weight
            )
            row += 1
    return matrix


def _pooled_residuals(z_values: np.ndarray, dataset: Dataset, exposure_weight: float) -> np.ndarray:
    if len(z_values) != 1:
        raise ValueError("pooled calibration requires one transformed parameter")
    q_value = logistic(float(z_values[0]))
    predictions: dict[tuple[str, int], float] = {}
    for year in dataset.calibration_years:
        opening = tuple(dataset.history.presence[(year - 1, shell_id)] for shell_id in dataset.shell_ids)
        inserted = tuple(dataset.history.insertions[(year, shell_id)] for shell_id in dataset.shell_ids)
        transition = annual_transition(opening, inserted, q_value, exposure_weight=exposure_weight)
        for index, shell_id in enumerate(dataset.shell_ids):
            predictions[(shell_id, year)] = transition.closing_count[index]
    weight = 1.0 / sqrt(len(dataset.shell_ids) * len(dataset.calibration_years))
    return np.asarray(
        [
            (
                predictions[(shell_id, year)]
                - dataset.history.presence[(year, shell_id)]
            )
            / dataset.shell_scales[shell_index]
            * weight
            for shell_index, shell_id in enumerate(dataset.shell_ids)
            for year in dataset.calibration_years
        ],
        dtype=float,
    )


def _pooled_jacobian(z_values: np.ndarray, dataset: Dataset, exposure_weight: float) -> np.ndarray:
    q_value = logistic(float(z_values[0]))
    derivative = q_value * (1.0 - q_value)
    weight = 1.0 / sqrt(len(dataset.shell_ids) * len(dataset.calibration_years))
    values: list[float] = []
    for shell_index, shell_id in enumerate(dataset.shell_ids):
        for year in dataset.calibration_years:
            exposure = (
                dataset.history.presence[(year - 1, shell_id)]
                + exposure_weight * dataset.history.insertions[(year, shell_id)]
            )
            values.append(
                -exposure * derivative / dataset.shell_scales[shell_index] * weight
            )
    return np.asarray(values, dtype=float).reshape((-1, 1))


def _initial_values(dataset: Dataset, exposure_weight: float, minimum_valid: int) -> tuple[tuple[float, ...], float, list[dict[str, object]]]:
    valid_by_shell: dict[str, list[float]] = {shell_id: [] for shell_id in dataset.shell_ids}
    raw: list[dict[str, object]] = []
    for shell_id in dataset.shell_ids:
        for year in dataset.calibration_years:
            opening = dataset.history.presence[(year - 1, shell_id)]
            inserted = dataset.history.insertions[(year, shell_id)]
            closing = dataset.history.presence[(year, shell_id)]
            exposure = opening + exposure_weight * inserted
            implied = (opening + inserted - closing) / exposure if exposure > 1.0e-12 else None
            valid = implied is not None and 0.0 < implied < 1.0
            if valid:
                valid_by_shell[shell_id].append(float(implied))
            raw.append(
                {
                    "shell_id": shell_id,
                    "event_year": year,
                    "exposure_count": exposure,
                    "implied_q": implied if implied is not None else "",
                    "included": valid,
                    "validity": "valid_strictly_interior" if valid else "excluded_noninterior",
                }
            )
    pooled = float(median([value for values in valid_by_shell.values() for value in values]))
    shell_values = tuple(
        float(median(valid_by_shell[shell_id]))
        if len(valid_by_shell[shell_id]) >= minimum_valid
        else pooled
        for shell_id in dataset.shell_ids
    )
    for row in raw:
        row["pooled_initial_q"] = pooled
    return shell_values, pooled, raw


def _starts(initial_z: tuple[float, ...], dimension: int, settings: dict, *, pooled: bool) -> list[tuple[str, np.ndarray]]:
    seed = int(settings["seed"])
    count = int(settings["latin_hypercube_starts"])
    starts: list[tuple[str, np.ndarray]] = [
        ("start_000_empirical", np.asarray(initial_z, dtype=float))
    ]
    sampler = qmc.LatinHypercube(d=dimension, seed=seed)
    points = qmc.scale(
        sampler.random(n=count),
        float(settings["z_lower"]),
        float(settings["z_upper"]),
    )
    for index, point in enumerate(points, start=1):
        prefix = "pooled_start" if pooled else "shell_start"
        starts.append((f"{prefix}_{index:03d}_lhs", np.asarray(point, dtype=float)))
    if len(starts) != 25:
        raise ValueError("the publication calibration requires 25 starts")
    return starts


def _fit_starts(
    starts: list[tuple[str, np.ndarray]],
    residual: Callable[[np.ndarray], np.ndarray],
    jacobian: Callable[[np.ndarray], np.ndarray],
    calibration: dict,
) -> list[dict[str, object]]:
    bounds = calibration["multistart"]
    optimizer = calibration["optimizer"]
    records: list[dict[str, object]] = []
    for start_id, initial in starts:
        result = least_squares(
            residual,
            initial,
            jac=jacobian,
            bounds=(
                np.full(len(initial), float(bounds["z_lower"])),
                np.full(len(initial), float(bounds["z_upper"])),
            ),
            method=str(optimizer["method"]),
            ftol=float(optimizer["ftol"]),
            xtol=float(optimizer["xtol"]),
            gtol=float(optimizer["gtol"]),
            max_nfev=int(optimizer["maximum_function_evaluations"]),
        )
        final_z = tuple(float(value) for value in result.x)
        final_q = tuple(logistic(value) for value in final_z)
        objective = sum(float(value) * float(value) for value in result.fun)
        records.append(
            {
                "start_id": start_id,
                "initial_z": ";".join(str(float(value)) for value in initial),
                "initial_q": ";".join(str(logistic(float(value))) for value in initial),
                "final_z": ";".join(str(value) for value in final_z),
                "final_q": ";".join(str(value) for value in final_q),
                "objective": objective,
                "optimizer_success": bool(result.success),
                "status_code": int(result.status),
                "termination_message": str(result.message),
                "first_order_optimality": float(result.optimality),
                "function_evaluations": int(result.nfev),
                "jacobian_evaluations": int(result.njev) if result.njev is not None else "",
                "finite": bool(np.isfinite(result.x).all() and np.isfinite(result.fun).all()),
            }
        )
    return records


def _parse_vector(value: object) -> tuple[float, ...]:
    return tuple(float(item) for item in str(value).split(";"))


def shell_specific_diagnostic(dataset: Dataset, model: dict) -> dict[str, object]:
    calibration = model["calibration"]
    weight = float(model["annual_transition"]["exposure_weight"])
    initial_q, _, initialization = _initial_values(
        dataset, weight, int(calibration["empirical_initialization"]["minimum_valid_shell_years"])
    )
    starts = _starts(
        tuple(inverse_logistic(value) for value in initial_q),
        len(dataset.shell_ids),
        calibration["multistart"],
        pooled=False,
    )
    runs = _fit_starts(
        starts,
        lambda values: _shell_residuals(values, dataset, weight),
        lambda values: _shell_jacobian(values, dataset, weight),
        calibration,
    )
    successful = [row for row in runs if row["optimizer_success"] and row["finite"]]
    if not successful:
        raise RuntimeError("shell-specific diagnostic optimization failed")
    best = min(successful, key=lambda row: float(row["objective"]))
    best_z = _parse_vector(best["final_z"])
    best_q = _parse_vector(best["final_q"])
    best_objective = float(best["objective"])
    lower = float(calibration["multistart"]["z_lower"])
    upper = float(calibration["multistart"]["z_upper"])
    profile_settings = calibration["shell_specific_profile"]
    contour = best_objective + max(
        float(profile_settings["minimum_objective_increase"]),
        float(profile_settings["objective_increase_fraction"]) * best_objective,
    )
    profile_rows: list[dict[str, object]] = []
    summary_rows: list[dict[str, object]] = []
    for parameter_index, shell_id in enumerate(dataset.shell_ids):
        grid = np.unique(
            np.append(
                np.linspace(lower, upper, int(profile_settings["grid_points"])),
                best_z[parameter_index],
            )
        )
        nuisance_start = np.delete(np.asarray(best_z), parameter_index)
        shell_points: list[dict[str, object]] = []
        for fixed_value in grid:
            fixed_z = float(fixed_value)

            def compose(nuisance: np.ndarray) -> np.ndarray:
                full = np.empty(len(best_z), dtype=float)
                cursor = 0
                for index in range(len(best_z)):
                    if index == parameter_index:
                        full[index] = fixed_z
                    else:
                        full[index] = nuisance[cursor]
                        cursor += 1
                return full

            result = least_squares(
                lambda nuisance: _shell_residuals(compose(nuisance), dataset, weight),
                nuisance_start,
                jac=lambda nuisance: np.delete(
                    _shell_jacobian(compose(nuisance), dataset, weight),
                    parameter_index,
                    axis=1,
                ),
                bounds=(np.full(len(best_z) - 1, lower), np.full(len(best_z) - 1, upper)),
                method=str(calibration["optimizer"]["method"]),
                ftol=float(calibration["optimizer"]["ftol"]),
                xtol=float(calibration["optimizer"]["xtol"]),
                gtol=float(calibration["optimizer"]["gtol"]),
                max_nfev=int(profile_settings["maximum_function_evaluations"]),
            )
            nuisance_start = np.asarray(result.x, dtype=float)
            objective = float(np.dot(result.fun, result.fun))
            row = {
                "shell_id": shell_id,
                "parameter_index": parameter_index,
                "fixed_z": fixed_z,
                "fixed_q": logistic(fixed_z),
                "objective": objective,
                "objective_increase": objective - best_objective,
                "optimizer_success": bool(result.success and np.isfinite(result.fun).all()),
                "function_evaluations": int(result.nfev),
            }
            profile_rows.append(row)
            shell_points.append(row)
        boundary = best_z[parameter_index] - lower <= 1.0e-6 or upper - best_z[parameter_index] <= 1.0e-6
        lower_closed = any(float(row["fixed_z"]) < best_z[parameter_index] and float(row["objective"]) >= contour for row in shell_points)
        upper_closed = any(float(row["fixed_z"]) > best_z[parameter_index] and float(row["objective"]) >= contour for row in shell_points)
        all_success = all(bool(row["optimizer_success"]) for row in shell_points)
        summary_rows.append(
            {
                "shell_id": shell_id,
                "parameter_index": parameter_index,
                "best_z": best_z[parameter_index],
                "best_q": best_q[parameter_index],
                "best_objective": best_objective,
                "contour_objective": contour,
                "lower_side_closed": lower_closed,
                "upper_side_closed": upper_closed,
                "all_profile_optimizations_successful": all_success,
                "boundary_contact": boundary,
                "boundary_only_behavior": boundary or not (lower_closed and upper_closed),
                "profile_passed": all_success and lower_closed and upper_closed and not boundary,
                "interpretation": "practical-identifiability objective contour; not a confidence interval",
            }
        )
    return {
        "initialization_rows": initialization,
        "multistart_rows": runs,
        "profile_rows": profile_rows,
        "summary_rows": summary_rows,
        "best_objective": best_objective,
        "best_q": best_q,
    }


def pooled_calibration(dataset: Dataset, model: dict) -> dict[str, object]:
    calibration = model["calibration"]
    weight = float(model["annual_transition"]["exposure_weight"])
    _, pooled_initial_q, initialization = _initial_values(
        dataset, weight, int(calibration["empirical_initialization"]["minimum_valid_shell_years"])
    )
    starts = _starts(
        (inverse_logistic(pooled_initial_q),),
        1,
        calibration["multistart"],
        pooled=True,
    )
    runs = _fit_starts(
        starts,
        lambda values: _pooled_residuals(values, dataset, weight),
        lambda values: _pooled_jacobian(values, dataset, weight),
        calibration,
    )
    successful = [row for row in runs if row["optimizer_success"] and row["finite"]]
    if not successful:
        raise RuntimeError("pooled calibration optimization failed")
    best = min(successful, key=lambda row: float(row["objective"]))
    best_z = _parse_vector(best["final_z"])[0]
    best_q = _parse_vector(best["final_q"])[0]
    best_objective = float(best["objective"])
    lower = float(calibration["multistart"]["z_lower"])
    upper = float(calibration["multistart"]["z_upper"])
    profile_settings = calibration["pooled_profile"]
    grid = np.unique(
        np.append(
            np.linspace(lower, upper, int(profile_settings["grid_points"])),
            best_z,
        )
    )
    profile_rows: list[dict[str, object]] = []
    for z_value in grid:
        z = float(z_value)
        residual = _pooled_residuals(np.asarray((z,)), dataset, weight)
        jacobian = _pooled_jacobian(np.asarray((z,)), dataset, weight)
        objective = float(np.dot(residual, residual))
        profile_rows.append(
            {
                "z_pool": z,
                "q_pool": logistic(z),
                "objective": objective,
                "objective_increase": objective - best_objective,
                "objective_gradient_z": float(2.0 * np.dot(residual, jacobian[:, 0])),
                "finite": bool(np.isfinite(objective)),
            }
        )
    contour_objective = best_objective + max(
        float(profile_settings["minimum_objective_increase"]),
        float(profile_settings["objective_increase_fraction"]) * best_objective,
    )
    admissible = [row for row in profile_rows if float(row["objective"]) <= contour_objective]
    lower_q = min(float(row["q_pool"]) for row in admissible)
    upper_q = max(float(row["q_pool"]) for row in admissible)
    lower_closed = any(float(row["z_pool"]) < best_z and float(row["objective"]) >= contour_objective for row in profile_rows)
    upper_closed = any(float(row["z_pool"]) > best_z and float(row["objective"]) >= contour_objective for row in profile_rows)
    gradients = [float(row["objective_gradient_z"]) for row in profile_rows]
    crossings = sum(left <= 0.0 < right for left, right in zip(gradients, gradients[1:], strict=False))
    flat_limit = best_objective + max(
        float(profile_settings["minimum_objective_increase"]),
        float(profile_settings["flat_objective_increase_fraction"]) * best_objective,
    )
    flat_z = [float(row["z_pool"]) for row in profile_rows if float(row["objective"]) <= flat_limit]
    flat_fraction = (max(flat_z) - min(flat_z)) / (upper - lower) if len(flat_z) >= 2 else 0.0

    analytic = _pooled_jacobian(np.asarray((best_z,)), dataset, weight)
    step = float(calibration["jacobian"]["finite_difference_step"])
    numerical = (
        _pooled_residuals(np.asarray((best_z + step,)), dataset, weight)
        - _pooled_residuals(np.asarray((best_z - step,)), dataset, weight)
    ).reshape((-1, 1)) / (2.0 * step)
    difference = np.abs(analytic - numerical)
    relative = difference / np.maximum(np.maximum(np.abs(analytic), np.abs(numerical)), 1.0e-12)
    singular = float(np.linalg.svd(analytic, compute_uv=False)[0])
    jacobian_check = {
        "method": "central_finite_difference",
        "row_count": int(analytic.shape[0]),
        "column_count": 1,
        "maximum_absolute_difference": float(np.max(difference)),
        "maximum_relative_difference": float(np.max(relative)),
        "analytic_norm": float(np.linalg.norm(analytic)),
        "numerical_norm": float(np.linalg.norm(numerical)),
        "singular_value": singular,
        "rank": 1 if singular > 0.0 else 0,
        "expected_rank": 1,
        "condition_indicator": 1.0,
    }

    opening, inserted, _, _, _ = _coordinate_arrays(dataset, dataset.calibration_years)
    exposure = opening + weight * inserted
    removed = best_q * exposure
    closing = opening + inserted - removed
    ledger = closing - opening - inserted + removed
    transition_summary = {
        "total_opening_stock": fsum(float(value) for value in opening),
        "total_insertions": fsum(float(value) for value in inserted),
        "total_exposure": fsum(float(value) for value in exposure),
        "total_exits": fsum(float(value) for value in removed),
        "total_predicted_closing_stock": fsum(float(value) for value in closing),
        "maximum_shell_wise_balance_residual": max(abs(float(value)) for value in ledger),
        "aggregate_balance_residual": (
            fsum(float(value) for value in closing)
            - fsum(float(value) for value in opening)
            - fsum(float(value) for value in inserted)
            + fsum(float(value) for value in removed)
        ),
    }
    best_values = [float(_parse_vector(row["final_q"])[0]) for row in successful]
    objective_values = [float(row["objective"]) for row in successful]
    relative_limit = float(calibration["basin_agreement"]["relative_objective_tolerance"])
    q_limit = float(calibration["basin_agreement"]["maximum_q_difference"])
    basin = [
        index
        for index, (objective, q_value) in enumerate(zip(objective_values, best_values, strict=True))
        if abs(objective - best_objective) / max(abs(best_objective), 1.0e-300) <= relative_limit
        and abs(q_value - best_q) <= q_limit
    ]
    return {
        "initialization_rows": initialization,
        "multistart_rows": runs,
        "profile_rows": profile_rows,
        "summary": {
            "best_z": best_z,
            "best_q": best_q,
            "best_lambda_per_year": annual_rate(best_q),
            "best_objective": best_objective,
            "contour_objective": contour_objective,
            "lower_contour_q": lower_q,
            "upper_contour_q": upper_q,
            "lower_side_closed": lower_closed,
            "upper_side_closed": upper_closed,
            "unique_interior_minimum": crossings == 1,
            "stationary_crossing_count": crossings,
            "boundary_contact": best_z - lower <= 1.0e-6 or upper - best_z <= 1.0e-6,
            "flat_range_fraction": flat_fraction,
            "materially_flat": flat_fraction > float(profile_settings["maximum_flat_range_fraction"]),
            "profile_passed": lower_closed and upper_closed and crossings == 1,
            "multistart_count": len(runs),
            "agreeing_start_count": len(basin),
            "maximum_q_difference": max(best_values) - min(best_values),
            "maximum_relative_objective_difference": (
                max(objective_values) - min(objective_values)
            ) / best_objective,
        },
        "jacobian_check": jacobian_check,
        "transition_summary": transition_summary,
    }


def verify_calibration_finite(result: dict[str, object]) -> None:
    summary = result["summary"]
    assert isinstance(summary, dict)
    if not all(isfinite(float(summary[key])) for key in ("best_z", "best_q", "best_objective")):
        raise RuntimeError("pooled calibration returned nonfinite values")
    if int(summary["agreeing_start_count"]) != int(summary["multistart_count"]):
        raise RuntimeError("pooled multistart calibration did not agree")
