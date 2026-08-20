# Methods reproduction

## Observation definition

The modeled state, (I_k(t)), is the end-of-year count of intact cataloged payload and rocket-body records assigned to altitude shell (k). The primary domain is [200, 2000) km, represented by nine contiguous 200-km shells. Shell assignment uses stored snapshot mean altitude and therefore does not reconstruct historical orbital migration.

The input (A_k(t+1)) is the calendar-year count of stored launch insertions. Recorded exits are used for accounting and diagnostics, not as the calibration target, because their physical cause is not identified.

## Annual transition

The one-year transition is

```text
I_k(t+1) = I_k(t) + A_k(t+1) - q_k [I_k(t) + 0.5 A_k(t+1)].
```

The midpoint convention exposes half of the within-year insertions to the effective exit term. The state and flows are counts; (q_k) is dimensionless per annual step.

## Reconstruction and accounting check

For every adjacent year and shell, the included aggregate histories must satisfy exactly:

```text
observed closing = observed opening + recorded insertions - recorded exits.
```

The check establishes internal catalog-record accounting. It does not attribute an exit to natural decay, controlled disposal, or another physical mechanism.

## Calibration data and objective

Calibration uses 2000-2014 only, initialized from end-of-year 1999 observations. For shell (k), the frozen scale is the larger of 10 records and the mean observed 2000-2014 closing count. The optimizer residual is the shell-scaled one-step residual multiplied by (1/\sqrt{9 \times 15}). The objective is the sum of squared optimizer residuals, giving equal total weight to each shell.

The exit fraction is represented through (q=\operatorname{logistic}(z)). Finite bounds on (z) are numerical safeguards, not probability priors.

## Shell-specific diagnostic formulation

The diagnostic formulation estimates one (q_k) per shell using 25 deterministic starts: one empirical start and 24 seeded Latin-hypercube starts. Practical identifiability is evaluated by fixing each transformed parameter over 41 grid locations plus the fitted value while reoptimizing the other eight coordinates. A profile passes only if every nuisance optimization succeeds, the 5% objective-increase contour closes on both sides, and the solution does not contact a numerical bound.

The shell-specific formulation is diagnostic. Its failure of practical identifiability is why the publication proceeds with the more restrictive pooled model.

## Pooled-exit calibration

The accepted formulation estimates one shared effective catalog-record exit fraction across all nine shells. It uses the same objective, 25 deterministic starts, trust-region reflective least squares, analytic derivatives, and strict optimizer tolerances listed in `config/model_config.yaml`.

The direct practical-identifiability profile uses 401 evenly spaced transformed-coordinate values plus the fitted value. The retained lower and upper sensitivity cases are the stored inner profile-grid values adjacent to the 5% objective-increase contour. They are not confidence limits or probabilistic uncertainty intervals.

## Out-of-sample evaluation

The untouched holdout is 2015-2019. The structural-stress period is 2020-2025. Neither period is used to select the pooled parameter.

One-step predictions use the observed previous end-of-year state. Recursive predictions initialize once from the observed state immediately before the period and thereafter use the preceding model prediction.

Two baselines are evaluated in both modes:

- Source-only: opening state plus realized insertions.
- Persistence: opening state with no net change.

The primary metrics are equal-shell shell-balanced normalized MAE and RMSE of the annual shell-summed residual. Mean annual aggregate bias is a signed diagnostic. Additional metrics are written to the reproduced result tables.

## Sensitivity and failure diagnosis

The lower, fitted, and upper stored profile cases are propagated without re-estimation. Residual diagnostics remain descriptive and do not alter the model. Mechanism classifications distinguish support in the included data from plausible but unobserved explanations.

## Figure verification

Reproduced vector PDFs are verified by source numerical results, expected count, file type, and nontrivial file size. Pixel identity is not required because fonts and vector-rendering metadata can differ across operating systems.
