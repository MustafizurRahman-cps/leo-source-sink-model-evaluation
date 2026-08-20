"""Relative-path configuration and aggregate-data interfaces."""

from __future__ import annotations

import csv
import hashlib
import json
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import yaml


YEARS = tuple(range(1957, 2026))
INPUT_FILES = (
    "annual_shell_history.csv",
    "annual_global_history.csv",
    "snapshot_altitude_histogram.csv",
    "debris_timing_proxies.csv",
    "debris_snapshot_constraints.csv",
    "shell_grid_diagnostics.csv",
)


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for block in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def read_yaml(path: Path) -> dict[str, Any]:
    value = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(value, dict):
        raise ValueError(f"configuration root must be a mapping: {path}")
    return value


def read_csv(path: Path) -> list[dict[str, str]]:
    with path.open("r", encoding="utf-8-sig", newline="") as handle:
        return list(csv.DictReader(handle))


def write_csv(path: Path, rows: list[dict[str, object]]) -> None:
    if not rows:
        raise ValueError(f"cannot write an empty table: {path}")
    fields: list[str] = []
    for row in rows:
        for field in row:
            if field not in fields:
                fields.append(field)
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as handle:
        writer = csv.DictWriter(handle, fieldnames=fields, extrasaction="ignore")
        writer.writeheader()
        writer.writerows(rows)


def write_json(path: Path, value: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n", encoding="utf-8")


@dataclass(frozen=True)
class History:
    shell_ids: tuple[str, ...]
    years: tuple[int, ...]
    presence: dict[tuple[int, str], float]
    insertions: dict[tuple[int, str], float]
    recorded_exits: dict[tuple[int, str], float]


def package_root_from(path: Path) -> Path:
    root = path.resolve()
    required = (root / "config", root / "data" / "analysis_ready", root / "src")
    if not all(item.is_dir() for item in required):
        raise ValueError(f"not a reproducibility-package root: {root}")
    return root


def verify_input_hashes(root: Path) -> dict[str, str]:
    data_dir = root / "data" / "analysis_ready"
    expected_path = data_dir / "input_hashes.json"
    expected = json.loads(expected_path.read_text(encoding="utf-8-sig"))
    if set(expected) != set(INPUT_FILES):
        raise ValueError("input hash registry is incomplete")
    observed: dict[str, str] = {}
    for name in INPUT_FILES:
        path = data_dir / name
        if not path.is_file():
            raise FileNotFoundError(path)
        observed[name] = sha256_file(path)
        if observed[name] != expected[name]:
            raise ValueError(f"analysis-ready input hash mismatch: {name}")
    return observed


def _load_shell_history(
    path: Path,
    shell_ids: tuple[str, ...],
) -> tuple[dict[tuple[int, str], float], dict[tuple[int, str], float], dict[tuple[int, str], float]]:
    rows = read_csv(path)
    presence: dict[tuple[int, str], float] = {}
    insertions: dict[tuple[int, str], float] = {}
    recorded_exits: dict[tuple[int, str], float] = {}
    for row in rows:
        year = int(row["year"])
        shell_id = row["shell_id"]
        if year not in YEARS or shell_id not in shell_ids:
            raise ValueError(f"unexpected coordinate in {path.name}: {year}, {shell_id}")
        key = (year, shell_id)
        if key in presence:
            raise ValueError(f"duplicate coordinate in {path.name}: {key}")
        values = tuple(float(row[field]) for field in ("intact_presence", "intact_insertions", "intact_recorded_exits"))
        component_pairs = (
            ("pay_presence", "rocket_body_presence", "intact_presence"),
            ("pay_insertions", "rocket_body_insertions", "intact_insertions"),
            ("pay_recorded_exits", "rocket_body_recorded_exits", "intact_recorded_exits"),
        )
        if any(value < 0.0 or not value.is_integer() for value in values):
            raise ValueError(f"counts must be nonnegative integers in {path.name}")
        for pay_field, body_field, intact_field in component_pairs:
            if int(row[pay_field]) + int(row[body_field]) != int(row[intact_field]):
                raise ValueError(f"PAY/R/B aggregation mismatch in {path.name}: {key}")
        presence[key], insertions[key], recorded_exits[key] = values
    expected = {(year, shell_id) for year in YEARS for shell_id in shell_ids}
    if set(presence) != expected:
        raise ValueError(f"incomplete shell grid in {path.name}")
    return presence, insertions, recorded_exits


def load_history(root: Path) -> History:
    model = read_yaml(root / "config" / "model_config.yaml")
    shell_rows = model["shell_grid"]["shells"]
    shell_ids = tuple(str(row["shell_id"]) for row in shell_rows)
    if len(shell_ids) != 9 or len(set(shell_ids)) != 9:
        raise ValueError("the publication model requires nine unique shells")
    for left, right in zip(shell_rows, shell_rows[1:], strict=False):
        if float(left["upper_km"]) != float(right["lower_km"]):
            raise ValueError("shell grid contains a gap or overlap")
    data = root / "data" / "analysis_ready"
    presence, insertions, recorded_exits = _load_shell_history(
        data / "annual_shell_history.csv", shell_ids
    )
    return History(
        shell_ids=shell_ids,
        years=YEARS,
        presence=presence,
        insertions=insertions,
        recorded_exits=recorded_exits,
    )


def validate_accounting(history: History) -> dict[str, object]:
    checks = 0
    maximum = 0.0
    for previous_year, year in zip(history.years, history.years[1:], strict=False):
        for shell_id in history.shell_ids:
            difference = history.presence[(year, shell_id)] - (
                history.presence[(previous_year, shell_id)]
                + history.insertions[(year, shell_id)]
                - history.recorded_exits[(year, shell_id)]
            )
            maximum = max(maximum, abs(difference))
            checks += 1
            if difference != 0.0:
                raise ValueError(f"aggregate accounting failed: {year}, {shell_id}")
    return {
        "checks_performed": checks,
        "maximum_absolute_difference_count": maximum,
        "passed": True,
    }
