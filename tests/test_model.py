from __future__ import annotations

from math import isclose

from leo_sourcesink.model import annual_transition


def test_shell_boundary_convention(model_config: dict) -> None:
    shells = model_config["shell_grid"]["shells"]
    assert float(shells[0]["lower_km"]) == 200.0
    assert float(shells[-1]["upper_km"]) == 2000.0
    for left, right in zip(shells, shells[1:], strict=False):
        assert float(left["upper_km"]) == float(right["lower_km"])
        boundary = float(left["upper_km"])
        assert not (float(left["lower_km"]) <= boundary < float(left["upper_km"]))
        assert float(right["lower_km"]) <= boundary < float(right["upper_km"])


def test_annual_transition_stock_flow_identity() -> None:
    result = annual_transition((100.0, 20.0), (10.0, 5.0), 0.1)
    assert max(abs(value) for value in result.ledger_residual_count) <= 1.0e-12
    assert all(value >= 0.0 for value in result.closing_count)


def test_q_zero_is_source_only() -> None:
    result = annual_transition((100.0, 20.0), (10.0, 5.0), 0.0)
    assert result.closing_count == (110.0, 25.0)
    assert result.exit_count == (0.0, 0.0)


def test_midpoint_exposure() -> None:
    result = annual_transition((100.0,), (20.0,), 0.1, exposure_weight=0.5)
    assert result.exposure_count == (110.0,)
    assert isclose(result.closing_count[0], 109.0, rel_tol=0.0, abs_tol=1.0e-15)
