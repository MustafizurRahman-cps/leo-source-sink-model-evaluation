# Troubleshooting

## `ModuleNotFoundError`

Run commands from the package root and install the pinned requirements into the active Python 3.12 environment:

```bash
python -m pip install -r requirements.txt
```

## Input hash mismatch

Do not edit files under `data/analysis_ready/`. Restore the package from a clean release and compare its files against `SHA256SUMS.txt`.

## Optimizer or numerical verification failure

Confirm the exact Python and dependency versions in `python_version.txt` and `requirements.txt`. Do not relax verification tolerances. Preserve `reproduced_results/verification.json` when reporting a failure.

## Matplotlib cannot write figures

Confirm that `reproduced_results/` is writable. The workflow uses a noninteractive backend and does not require a display server.

## Reproduction runs but figures differ visually

Font metrics and PDF metadata can differ by operating system. The verifier checks numerical figure sources and key properties rather than pixel identity. Confirm that all 15 PDFs exist and that numerical verification passes.

## Offline execution

Package execution does not make network requests. Dependency installation may require an internet connection or a local package cache; after installation, disconnecting the network does not affect the workflow.
