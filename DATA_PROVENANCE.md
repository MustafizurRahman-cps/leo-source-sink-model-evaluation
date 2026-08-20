# Data provenance

The original analysis used one authoritative stored catalog workbook. The preserved workbook and associated local metadata do not fully retain the upstream retrieval record needed to independently verify the provider, original query, or extraction timestamp. The raw workbook is therefore not redistributed in this public reproducibility package.

The package contains publication-relevant aggregate and derived analysis inputs sufficient to reproduce:

- shell-level and aggregate PAY/R/B histories;
- accounting checks;
- model calibration and practical-identifiability diagnostics;
- untouched-holdout and structural-stress evaluations;
- source-only and persistence baselines;
- fixed-parameter sensitivity calculations;
- residual diagnostics, result tables, and publication figures.

The included `data/analysis_ready/` files contain aggregate research quantities rather than object-level catalog records. Computational reproduction from these files is distinct from independent replication of the original catalog extraction.

Users wishing to rebuild the analysis from an external raw catalog must supply a compatible source dataset and apply the observation definitions documented in `docs/METHODS_REPRODUCTION.md` and `docs/DATA_DICTIONARY.md`. Any such reconstruction should also document the source provider, retrieval query, retrieval date, and applicable source-data terms.

Historical shell membership is assigned from static snapshot mean altitude because historical yearly orbital positions are unavailable. Recorded exits are catalog accounting events; their physical cause is not identified. Debris timing series are explicit deterministic proxies and do not represent a reconstructed physical fragment-birth chronology.
