# Reproducibility Verification Report

Package version: **1.0.0**  
Verification date: **2026-08-20**

This report records controlled verification of the release package. The reproduction workflow uses only files distributed in the package after the Python dependencies have been installed. The analysis code contains no network retrieval step.

| Check | Result | Evidence |
|---|---|---|
| Package-only execution | **PASS** | Reproduction uses the distributed aggregate inputs and package code |
| Python version | **PASS** | Python 3.12 target; verified environment recorded in `python_version.txt` |
| Dependency specification | **PASS** | `requirements.txt` and `environment.yml` included |
| Unit tests | **PASS** | 11 tests passed in controlled verification |
| Calibration reproduction | **PASS** | Full pipeline and expected-result comparison |
| Pooled q reproduced | **PASS** | Full-precision comparison with `reference_results/expected_results.json` |
| Identifiability diagnostics | **PASS** | Profile and Jacobian checks satisfy documented criteria |
| Holdout metrics | **PASS** | One-step, recursive, source-only, and persistence results verified |
| Structural-stress metrics | **PASS** | One-step, recursive, source-only, and persistence results verified |
| Sensitivity analysis | **PASS** | Stored 5% objective-contour bounds and propagated results verified |
| Figures | **PASS** | 15 vector PDF figures generated and numerical source properties verified |
| Tables | **PASS** | Reproduction tables generated and headline tables verified |
| External parent-project dependency | **NONE** | Public reproduction does not require the private parent project |
| Raw authoritative catalog included | **NO** | Aggregate and derived analysis inputs only |
| Data-provenance limitation documented | **YES** | See `DATA_PROVENANCE.md` and `REPRODUCIBILITY_SCOPE.md` |
| Software license | **PASS** | MIT License included in `LICENSE` |
| Separate data-use notice | **PASS** | See `DATA_LICENSE.md` |
| Privacy/security scan | **PASS** | No absolute user paths, credentials, API keys, or secrets; only intended public author contact addresses |

Successful execution ends with:

```text
REPRODUCTION PASS
```

Final overall status: **REPRODUCIBILITY PACKAGE PASS**

This status refers to computational reproduction from the included analysis-ready aggregate inputs. It does not claim independent replication of the original source-catalog extraction or resolve observational limitations described in the associated article.
