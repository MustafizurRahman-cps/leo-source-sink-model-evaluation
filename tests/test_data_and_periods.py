from __future__ import annotations

from leo_sourcesink.io import load_history, validate_accounting, verify_input_hashes


def test_analysis_ready_hashes(package_root) -> None:
    assert len(verify_input_hashes(package_root)) == 6


def test_aggregate_accounting(package_root) -> None:
    result = validate_accounting(load_history(package_root))
    assert result == {
        "checks_performed": 612,
        "maximum_absolute_difference_count": 0.0,
        "passed": True,
    }


def test_temporal_boundaries(dataset) -> None:
    assert dataset.calibration_years == tuple(range(2000, 2015))
    assert dataset.holdout_years == tuple(range(2015, 2020))
    assert dataset.stress_years == tuple(range(2020, 2026))
    assert not set(dataset.calibration_years) & set(dataset.holdout_years)
    assert not set(dataset.holdout_years) & set(dataset.stress_years)


def test_pooled_parameter_configuration(model_config: dict) -> None:
    settings = model_config["calibration"]["multistart"]
    assert settings["seed"] == 20260724
    assert settings["latin_hypercube_starts"] == 24
    assert model_config["annual_transition"]["exposure_weight"] == 0.5
