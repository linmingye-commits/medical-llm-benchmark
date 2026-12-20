# Evaluate a model from its answers

The scorer uses Python 3.10+ and the standard library. You control inference.
It sends no requests, loads no weights and needs no Slurm environment. Run from
the repository root. Keep all task and raw prediction files private under
`local/`. See [data attribution and usage](../DATA_NOTICE.md).

## 1. Choose a split

Use the released [inputs](../data/MEDEC-MS-Paired/README.md) for inference. Save predictions separately, following section 2 below. From a current checkout, run the following for the 269-pair test split.

```bash
python3 scripts/download_data.py --split test
python3 -m evaluation.benchmark validate --split test --a local/my-model/test/a.jsonl --b1 local/my-model/test/b1.jsonl
python3 -m evaluation.benchmark score --split test --a local/my-model/test/a.jsonl --b1 local/my-model/test/b1.jsonl --output local/my-model/test-report
```

Use `train` (960 pairs), `test` (269) or `validation` (256, alias `val`) consistently in the command and paths. Downloading with `--split all` prepares all three for separate evaluation. Only the download step accesses the network. For offline use, give the scorer `--source-dir` pointing to a directory containing the pinned CSV. The scorer reconstructs references locally, verifies published hashes and refuses any mismatched prompt or ID. Use Python without -O.

The split flag works with export, validate, score, single-track submissions and multiple models. Keep the same split for every model. Each output directory must be new. CSV rates are fractions. Blank fields indicate undefined or absent metrics. Inspect failures even when validation succeeds. The JSON field `b1.funnel` includes reverse PSR, with the repaired target required to outrank every other score in both versions. Forward and reverse use all pairs, counting invalid pairs as failures. Funnel stages count only complete scores. The net difference is exploratory.

### Legacy validation path without --split

If the two prepared directories already exist, skip reconstruction. For a new
checkout, use the [pinned official data instructions](reproduction.md) or run

```bash
python3 scripts/download_data.py --output local/upstream/MEDEC
python3 scripts/prepare_data.py --official-repo local/upstream/MEDEC --output local/data_a7
python3 scripts/prepare_b1.py --a7-dir local/data_a7 --output local/data_b1
python3 -m evaluation.benchmark export --output local/questions
```

The export produces `a.jsonl` and `b1.jsonl`, each with 512 independent requests.
Each line holds only `request_id` and `user`. IDs are deterministic opaque hashes.
This reduces accidental leakage. It does not conceal the answers from someone
with the public sources. Export and scoring verify the actual task and gold
bytes against repository checksums. Use `--a-dir` and `--b1-dir` for other
prepared paths. The evaluator uses the A gold file for both tracks.

## 2. Generate independently

Send exactly the **user** value as one new user message for each request.
Keep IDs outside model context. Never show paired notes together, include gold
fields, truncate notes, or remove explanations from responses. Record model
revision, template, decoding, precision and output constraints in your run notes.
Use distinct run labels to distinguish settings. A model label cannot verify
which model produced the answers.

- A uses zero-based printed IDs or the literal `NONE`, with free generation
  (A0 strict and A1 first line) or [A2 constrained generation](a2.md).
  Keep each protocol in its own file. Use strict scoring for A2.
- B1 uses one-based IDs and one integer from 0 to 100 for every segment.
  Use `free`, `json_schema`, or `constrained` (historical fixed grammar).
  Changing constraints can affect scores. Report protocols separately.
  The parser aligns by key and accepts reordered valid keys. No sum constraint.
- Use the same label on both tracks. One prediction file per model and track.
  Preserve blank, refused and malformed answers. Map normal completion to
  `stop`, token exhaustion to `length`, and unavailable responses to `error`
  with an empty raw string. Only mark a confirmed normal finish as `stop`.

The [line schema](submission_schema.json) describes the five required fields.
Here is an offline serialization example for a response you already obtained.
The raw B1 JSON remains a **string** inside each JSONL row.

```python
import json

def save_answer(stream, task, text, reason, model, protocol):
    row = dict(request_id=task["request_id"], raw_output=text,
               finish_reason=reason, model=model, protocol=protocol)
    print(json.dumps(row, ensure_ascii=False), file=stream)
```

## 3. Check and score

```bash
python3 -m evaluation.benchmark validate --a local/run1/a.jsonl --b1 local/run1/b1.jsonl
python3 -m evaluation.benchmark score --a local/run1/a.jsonl --b1 local/run1/b1.jsonl --output local/report1
```

Either track may be omitted. A alone gives Evaluation I. B1 alone gives II
and III. Both together add the A persistence subgroups. Use a new output path
each time. No historical result or raw response is written into the report.

Structural errors stop the run (missing, repeated or foreign IDs, mixed labels
or protocols within a file, unexpected fields, invalid envelope). Validation
reports response failures without discarding the submission. An error outcome
cannot receive credit. Strict A requires normal completion and one valid answer.
First-line A is secondary and can salvage a complete LF/CRLF-terminated answer
before truncation. Invalid answers remain in the full A denominator.

B1 requires valid JSON, exact keys, integer scores and normal completion.
A pair with either answer invalid is excluded from score calculations, counted
in `missing_pairs`, and never treated as all-zero. Report validity alongside
all scores. Incomplete B1 estimates are conditional and should not be presented
as full-cohort scores. State counts sum to valid pairs. Normalized coverage
within valid pairs and `b1.coverage` over all pairs have different denominators.
See [metric definitions](experiment_design.md).

## 4. Compare models

Repeat flags in matching model order. The comparison below uses two files per run.

```bash
python3 -m evaluation.benchmark score --a local/run1/a.jsonl --b1 local/run1/b1.jsonl --a local/run2/a.jsonl --b1 local/run2/b1.jsonl --output local/comparison
```

- `summary.csv` gives strict A results, PWR, PSR and supporting rates.
- `summary.json` contains per-run point estimates and first failure reason per
  invalid response, plus paired comparisons on each metric's common cases.
  `summary.svg` shows selected per-run rates, each with its own denominator.
- Within `pairwise`, differences and intervals use **first minus second** on
  shared eligible IDs. Persistence therefore requires both models to localize
  the error. Weight metrics require both versions nonzero for both models.
  Check `same_protocol` before interpreting comparisons. With three or more
  runs, `all_common` gives ordered means on all-model intersections.
- New 95% intervals use 2,000 seeded, paired case resamples by default.
  The same case IDs in the chosen split are drawn with replacement across runs and both versions.
  Conditional denominators are recomputed on each draw. Empty draws are
  excluded and counted via `bootstrap_valid`. Bounds select sorted indices
  floor(q × (valid draws − 1)) for q = .025 and .975. These intervals cover
  key rates, drops and paired wins. AUC, ranks and Oracle are point estimates.
  This procedure is independent of archived interval implementations.
  Set `--bootstrap 0` for points only or set `--seed` and `--bootstrap`.
  A zero denominator yields no estimate. No smoothing or uniform replacement.

## Paired separation rate (PSR)

For each B1 pair, the target in the erroneous note must strictly outscore
every other segment in that note and every segment in the repair. A tie fails.
A zero repair vector is valid. An all-zero erroneous vector fails. For this
metric, invalid B1 pairs receive zero credit in the full split denominator.
Missing submission rows still fail validation. See `b1.psr` in each run and
`intervals["b1.psr"]` for its case-bootstrap interval.

This is a retrospective ranking criterion on independently elicited scores,
assuming within-pair comparability. It matches the per-case feasible count
under the unique-maximum threshold rule. It does not require an actual NONE
decision. A wrong segment scored 80 in the repair still permits a pass if the
original target scored 90 and was uniquely highest. Report A both-correct
separately. PSR was selected after inspecting historical results.
