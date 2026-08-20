# Analysis-ready data

`analysis_ready/` contains the minimum aggregate inputs used by the public workflow:

- `annual_shell_history.csv`: annual PAY, rocket-body, and combined intact counts, insertions, and recorded exits for nine 200-km shells in [200, 2000) km.
- `annual_global_history.csv`: aggregate annual PAY, rocket-body, and intact histories used in publication figures.
- `snapshot_altitude_histogram.csv`: 50-km aggregate histogram counts used for the snapshot-altitude figure; no object-level records or identifiers are included.
- `debris_timing_proxies.csv`: aggregate deterministic debris timing proxies used only for the retained sensitivity figure.
- `debris_snapshot_constraints.csv`: aggregate endpoint constraints accompanying the debris proxy evidence.
- `shell_grid_diagnostics.csv`: aggregate coarse/moderate shell-grid diagnostics.
- `input_hashes.json`: required SHA-256 values checked before every reproduction.

The authoritative raw catalog is excluded. See `../DATA_PROVENANCE.md` and `../DATA_LICENSE.md`.
