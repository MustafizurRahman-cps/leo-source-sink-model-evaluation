# Result traceability

| Publication result | Reproduction code | Included input | Reproduced output | Publication location | Machine-verification field |
|---|---|---|---|---|---|
| Exact PAY/R/B accounting | `io.validate_accounting` | `annual_shell_history.csv` | `headline_results.json` | Data and reconstruction | `input_validation.accounting_*` |
| Shell-specific practical nonidentifiability | `calibration.shell_specific_diagnostic` | `annual_shell_history.csv` | `shell_specific_identifiability_summary.csv` | Calibration; Supplementary Figure S3 | `shell_specific_diagnostic.*` |
| Accepted pooled effective exit fraction | `calibration.pooled_calibration` | `annual_shell_history.csv` | `pooled_calibration_summary.csv` | Model calibration; Main Figure 5 | `pooled_calibration.pooled_q` |
| Calibration objective and multistart agreement | `calibration.pooled_calibration` | `annual_shell_history.csv` | `pooled_multistart.csv` | Calibration | `pooled_calibration.objective`, `multistart_count`, `agreeing_start_count` |
| Analytic-derivative and ledger checks | `calibration.pooled_calibration` | `annual_shell_history.csv` | `pooled_calibration_summary.csv` | Numerical diagnostics | `pooled_calibration.jacobian_*`, `stock_flow_*` |
| Untouched-holdout one-step performance | `evaluation.evaluate_period` | `annual_shell_history.csv` | `holdout_overall_metrics.csv` | Out-of-sample evaluation; Main Figure 6 | `holdout.one_step__*` |
| Untouched-holdout recursive performance | `evaluation.evaluate_period` | `annual_shell_history.csv` | `holdout_overall_metrics.csv` | Out-of-sample evaluation | `holdout.recursive__*` |
| Structural-stress performance | `evaluation.evaluate_period` | `annual_shell_history.csv` | `structural_stress_overall_metrics.csv` | Structural-stress evaluation; Main Figure 6 | `structural_stress.*` |
| Source-only and persistence comparisons | `evaluation.baseline_predictions` | `annual_shell_history.csv` | `*_model_baseline_comparison.csv` | Baseline comparison; Main Figure 6 | period keys ending in `source_only` and `persistence` |
| Fixed-q sensitivity | `evaluation.q_contour_sensitivity` | shell history and pooled profile | `*_q_contour_sensitivity.csv` | Sensitivity; Supplementary Figure S6 | `pooled_calibration.contour_q_*` |
| Shell-dependent residual pattern | `evaluation.failure_summaries` | shell history and predictions | `shell_failure_summary.csv` | Failure diagnosis; Main Figure 7; Supplementary Figures S4-S5 | `failure_diagnostics.*` plus table |
| Temporal error growth and cancellation | `evaluation.failure_summaries` | shell history and predictions | `temporal_failure_summary.csv` | Failure diagnosis; Main Figure 8 | table and primary metrics |
| Mechanism evidence classification | publication configuration and `plotting.generate_figures` | reproduced diagnostics | `mechanism_evidence_classification.csv` | Main Figure 9 | figure-source properties |
| Snapshot altitude distribution | `plotting.generate_figures` | `snapshot_altitude_histogram.csv` | `main_figure_01.pdf` | Data description | figure-source properties |
| Global intact histories | `plotting.generate_figures` | `annual_global_history.csv` | Main Figures 3-4 | Data and reconstruction | figure-source properties |

All paths in this table are internal to the public package. `reference_results/expected_results.json` is the authoritative machine-verification source.
