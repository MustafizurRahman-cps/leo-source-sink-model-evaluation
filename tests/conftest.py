from __future__ import annotations

import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "src"))

from leo_sourcesink.calibration import build_dataset, pooled_calibration
from leo_sourcesink.io import load_history, read_yaml


@pytest.fixture(scope="session")
def package_root() -> Path:
    return ROOT


@pytest.fixture(scope="session")
def model_config(package_root: Path) -> dict:
    return read_yaml(package_root / "config" / "model_config.yaml")


@pytest.fixture(scope="session")
def dataset(package_root: Path, model_config: dict):
    periods = read_yaml(package_root / "config" / "evaluation_periods.yaml")
    return build_dataset(load_history(package_root), periods, model_config)


@pytest.fixture(scope="session")
def pooled_result(dataset, model_config: dict) -> dict:
    return pooled_calibration(dataset, model_config)
