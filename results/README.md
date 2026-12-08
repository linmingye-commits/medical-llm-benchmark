# Results, scope and approval

records/ contains reviewed numeric-only records whose public release was
explicitly approved by the project owner on 2026-12-08. Raw model
responses, explanations, notes and author corrected sentences are excluded.
summaries/ separates recomputed core point estimates, original reported
intervals, and report-only B2/C1 aggregates. The latter are not reconstructible
per-case observations. No clinical narratives or free-form answers are included.

No rerun or new inference is used to produce these exports. See source_map.json
and reproduction.md. Persisted historical summaries are not overwritten by replay;
scripts/reproduce.py writes only to a separate local/ path by default.
