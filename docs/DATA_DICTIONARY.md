# Data dictionary

## `data/analysis_ready/annual_shell_history.csv`

One row per complete year and 200-km shell for 1957-2025.

| Field | Meaning | Unit |
|---|---|---|
| `year` | Complete calendar/end-of-year observation year | year |
| `shell_id` | Stable shell identifier | text |
| `shell_lower_km`, `shell_upper_km` | Half-open shell bounds | km |
| `pay_presence`, `rocket_body_presence`, `intact_presence` | End-of-year catalog-record counts | count |
| `pay_insertions`, `rocket_body_insertions`, `intact_insertions` | Stored launch-date events in the year | count/year |
| `pay_recorded_exits`, `rocket_body_recorded_exits`, `intact_recorded_exits` | Stored recorded-exit events in the year | count/year |
| `state_timing` | State timing convention | text |
| `event_timing` | Flow timing convention | text |
| `shell_assignment` | Historical shell-assignment limitation | text |

For each presence, insertion, and exit quantity, `intact = PAY + rocket body` is checked on load.

## `data/analysis_ready/annual_global_history.csv`

One row per complete year for 1957-2025. Fields are the global-domain counterparts of the presence, insertion, and recorded-exit fields above and are used for publication figures.

## `data/analysis_ready/snapshot_altitude_histogram.csv`

| Field | Meaning |
|---|---|
| `object_type` | PAY, R/B, DEB, or UNK category |
| `bin_lower_km`, `bin_upper_km` | Half-open 50-km snapshot mean-altitude bin |
| `count` | Aggregate catalog-record count |
| `aggregation` | Description of the aggregation |

This file contains no object identifiers or row-level catalog records.

## `data/analysis_ready/debris_timing_proxies.csv`

Aggregate deterministic timing proxies for debris records. `proxy_case` identifies the assumed timing rule; `delay_years` records its deterministic delay. `physical_history_claim` is false. These data support sensitivity visualization only.

## `data/analysis_ready/debris_snapshot_constraints.csv`

Aggregate snapshot-derived endpoint constraints. `annual_history_asserted` and `physical_history_claim` are false.

## `data/analysis_ready/shell_grid_diagnostics.csv`

Aggregate diagnostics for coarse and moderate static shell grids, including endpoint counts, sparse-shell flags, missing-altitude fractions, and the explicit static-assignment limitation.

## Generated prediction fields

| Field | Meaning |
|---|---|
| `observed_opening_count` | Previous observed end-of-year state |
| `predicted_opening_count` | Opening state used by the prediction mode |
| `insertion_count` | Realized calendar-year insertions |
| `exposure_count` | Opening plus half of annual insertions |
| `exit_count` | Fitted effective exit flow |
| `predicted_closing_count` | Model closing state |
| `observed_closing_count` | Observed end-of-year state |
| `residual_count` | Predicted minus observed |
| `shell_scale_count` | Frozen calibration-period normalization |
| `ledger_residual_count` | Numerical stock-flow closure residual |
