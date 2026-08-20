# Out-of-sample evaluation of a reduced-order LEO source-sink model

## Overview

This repository is the computational reproducibility package for *Out-of-sample evaluation of a reduced-order LEO source-sink model: Catalog reconstruction, baseline comparison, and failure diagnosis*. It reproduces the reported calibration, evaluation, diagnostics, tables, and figures from the included analysis-ready aggregate data.

## Scientific question

Can a transparent reduced-order model with realized annual launch insertions and one shared effective catalog-record exit fraction reproduce later observed shell-level intact-object histories, and what can its out-of-sample failures reveal about omitted structure?

## What this repository reproduces

- Annual PAY/R/B shell histories and exact aggregate accounting checks.
- Shell-specific calibration and practical-identifiability diagnostics.
- The accepted pooled-exit calibration and objective profile.
- 2015-2019 untouched-holdout one-step and recursive predictions.
- 2020-2025 structural-stress one-step and recursive predictions.
- Source-only and persistence baselines.
- Fixed-q contour sensitivity and shell/temporal residual diagnostics.
- Nine main figures, six supplementary figures, and publication-facing result tables.

## Important evidence boundary

The authoritative stored catalog workbook used upstream is not distributed. The preserved workbook and local metadata do not fully retain the upstream retrieval record needed to independently verify the provider, original query, or extraction timestamp. This package therefore supports **computational reproduction from the included aggregate inputs**, not independent replication of the original catalog extraction. See [DATA_PROVENANCE.md](DATA_PROVENANCE.md) and [REPRODUCIBILITY_SCOPE.md](REPRODUCIBILITY_SCOPE.md).

The effective exit fraction is a dataset-level catalog-record parameter. It is not a physical decay probability and does not establish equal orbital lifetimes across altitude shells.

## Repository structure

- `config/`: model, period, optimizer, metric, and publication settings.
- `data/analysis_ready/`: aggregate and derived inputs used by the public reproduction workflow.
- `src/leo_sourcesink/`: reusable model, calibration, evaluation, plotting, and verification code.
- `scripts/`: reproduction entry points.
- `tests/`: focused scientific and reproducibility tests.
- `reference_results/`: frozen machine-readable results and reference vector figures.
- `reproduced_results/`: generated outputs only.
- `docs/`: methods, data dictionary, traceability, tolerances, and troubleshooting.

## System requirements

- Python 3.12 (verified with Python 3.12.13).
- A platform supported by NumPy, SciPy, Matplotlib, PyYAML, and pytest.
- No network connection is used during analysis after dependencies are installed.

## Installation

Create a virtual environment:

```bash
python -m venv .venv
```

On Windows:

```powershell
.venv\Scripts\Activate.ps1
```

On macOS or Linux:

```bash
source .venv/bin/activate
```

Install the pinned dependencies:

```bash
python -m pip install -r requirements.txt
```

## Quick reproduction

From the repository root, run:

```bash
pytest -q
python scripts/reproduce_all.py
```

Successful execution ends with:

```text
REPRODUCTION PASS
```

## Expected runtime

Runtime depends on hardware; no controlled cross-platform benchmark is claimed.

## Expected outputs

Generated files are written under `reproduced_results/`. The principal machine-readable result is `reproduced_results/headline_results.json`; the human-readable summary is `reproduced_results/REPRODUCTION_REPORT.md`.

## Verifying an existing run

`scripts/reproduce_all.py` performs numerical verification automatically. To verify an existing run without regenerating it:

```bash
python scripts/verify_reproduction.py
```

Exact comparisons are used for counts, identifiers, period boundaries, ranks, and deterministic flags. Documented floating-point tolerances are used for fitted and derived numerical quantities; see [docs/VERIFICATION_TOLERANCES.md](docs/VERIFICATION_TOLERANCES.md).

## Data provenance and limitations

Only publication-relevant aggregate and derived research data are included. Historical shell assignment uses static snapshot mean altitude, and recorded exits do not identify natural decay, controlled disposal, or another physical cause. Debris timing inputs are explicit proxies rather than physical fragment-birth histories.

The raw authoritative workbook is not redistributed. See [DATA_PROVENANCE.md](DATA_PROVENANCE.md) for the provenance boundary and [DATA_LICENSE.md](DATA_LICENSE.md) for the data-use notice.

## Citation

Use the metadata in [CITATION.cff](CITATION.cff). A persistent DOI will be added after the versioned release is archived in a DOI-granting repository such as Zenodo.

## License

Software and associated code are released under the [MIT License](LICENSE).

The MIT License does not apply to third-party source data. The included aggregate and derived research files are covered by the separate notice in [DATA_LICENSE.md](DATA_LICENSE.md).

## Contact

For questions about the reproducibility package:

- Mustafizur Rahman — mrahman28@miners.utep.edu

For correspondence regarding the associated article:

- Tzu-Liang (Bill) Tseng — btseng@utep.edu
