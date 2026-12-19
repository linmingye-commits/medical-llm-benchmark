# Results, scope and approval

[Qwen2.5-Instruct across all three splits](qwen2.5/README.md) includes the 269-pair replication, 960 supplementary pairs, 256 development pairs and a CPU replay. The original validation files remain unchanged.

records/ contains reviewed numeric-only records whose public release was
explicitly approved by the project owner on 2026-12-08. Raw model
responses, explanations, notes and author corrected sentences are excluded.
summaries/ separates recomputed core point estimates, original reported
intervals, and report-only B2/C1 aggregates. The latter are not reconstructible
per-case observations. No clinical narratives or free-form answers are included.

No rerun or new inference is used to produce these exports. See source_map.json
and reproduction.md. Persisted historical summaries are not overwritten by replay;
scripts/reproduce.py writes only to a separate local/ path by default.

## Four-model extension

Each line of records/four_models.jsonl is an array in this order:

`[model_size, case_id, target, A2_error_answer, A2_repair_answer, B1_error_scores, B1_repair_scores]`

Indices are zero-based. The score vectors follow the original segment order
after mapping B1 display numbers back to indices. A2 answers are canonical
strings. Data come from verified A2 submissions, archived B1-fix vectors for
7B/32B and validated B1 submissions for 14B/72B. Use scripts/replay_four.py
to verify summaries/four_models.json. Each model has 256 matched cases.
The historical free-generation records and analyses remain separate.
