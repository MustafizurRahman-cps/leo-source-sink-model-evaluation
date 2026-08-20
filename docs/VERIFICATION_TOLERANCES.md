# Verification tolerances

The verifier separates exact structural checks from floating-point comparisons.

| Quantity | Rule | Rationale |
|---|---|---|
| Counts, year boundaries, shell IDs, ranks, start counts, pass/fail flags | Exact equality | These values are discrete and deterministic. |
| Aggregate input accounting | Exact zero difference | Included counts are integer-valued and obey an exact identity. |
| Accepted pooled q, transformed z, objective, contour cases, and stock-flow residuals | Absolute tolerance `1e-12` | Matches the strict reproducibility tolerance of the verified calibration while allowing final-bit serialization differences. |
| Reported evaluation metrics | Absolute tolerance `1e-10` | The metrics are deterministic sums and square roots; this tolerance is much smaller than publication precision. |
| Shell-specific fitted q values | Absolute tolerance `1e-6` | The shell-specific formulation is intentionally rejected for practical nonidentifiability; `1e-6` is the predeclared multistart basin agreement limit and does not turn those estimates into accepted parameters. Profile pass/fail outcomes remain exact. |
| Central finite-difference discrepancy | Must match within `1e-8` and remain below `1e-8` | `1e-8` is the predeclared analytic-derivative acceptance bound. The discrepancy itself is at machine-roundoff scale and can vary slightly by numerical platform. Jacobian rank remains exact. |
| Figure files | PDF signature, count, and nontrivial size; source data verified numerically | Vector font embedding and metadata are platform-dependent, so pixel or byte identity is not scientifically meaningful. |

No tolerance is selected by looking at whether a scientific conclusion passes. The values above follow the frozen numerical contracts or the scale of deterministic floating-point accumulation.
