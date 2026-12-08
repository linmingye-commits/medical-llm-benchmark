# Source versions and light adaptations

- A7/A32 scripts: recovered verbatim from the previously audited complete-code
  snapshot, with each original byte hash checked. They retain distinct versions.
- A7 preparation: executed as-is in a fresh work directory; no filtering or
  medical-content rule is changed.
- B1-fix parser, grammar and recovery: verbatim formal B1e_constrained source.
- B1 input adapter: transcribes the historical one-based object transformation;
  acceptance requires the entire reconstructed tasks file to match the recorded
  SHA256, not only a semantic similarity check.
- Run wrapper: replaces a private weight path with a required CLI argument;
  isolates outputs; exposes smoke directly; removes obsolete free-generation
  pilot prerequisites. It preserves the selected final protocol and model scores.
  Old smoke/evaluator output-directory plumbing is aligned in the new directory.
- Numeric exports: whitelist case IDs, canonical predictions, target indices,
  vectors and subgroup flags. No raw explanation, narrative or private metadata.
- evaluation/metrics.py: standard-library adapters of historical formulas from
  A score.py, B1 analyze.py and extra_analysis.py, plus the verified normalization
  audit. Point estimates are compared against the actual saved formal results.
- First-line parsing: exported predictions reflect the audited historical
  endpoint. It is a secondary sensitivity analysis; original strict predictions
  remain alongside it. No free text is reinterpreted to improve scores here.
- The later A scoring audit is also retained verbatim in
  `evaluation/legacy/a_scoring_audit/`. Its ASCII parser and LF/CRLF-only first-line
  rule provide the recorded sensitivity endpoints and paired bootstrap
  (seed 20261206). Original GPU-runner parsers remain in their historical snapshots;
  they are not advertised as a single unified historical parser version.

Initial 50-pair A0, original B1 missing-array runs, factor-selection pilots and
failed implementation attempts remain in the unmodified private history. They
are not labeled as the formal release. See provenance/source_map.json for
relative source identities, transformations and checksums; private source paths
are kept outside this public candidate.
