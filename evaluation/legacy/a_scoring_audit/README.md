# Executed A parser/scoring audit

These three files are unchanged snapshots of the later CPU scoring audit.
They preserve ASCII strict parsing, LF/CRLF first-line sensitivity scoring,
separate denominators, target-choice tables, exact McNemar tests and seeded
paired-case bootstrap. `common.py` also contains the historical array-B1 helper;
that helper is not the formal B1-fix parser or an endorsed alternative protocol.

Run `stage_a.py` only with complete separately obtained raw A run directories,
as described in `docs/reproduction.md`. Its generated output contains original
answers and local paths and must remain private. The public numeric-only audit
summary is in `results/summaries/a_parser_audit.json`.
