# Counterfactual Evaluation of Medical Error Detection

[MedErrBench supplement · 525 new pairs and Qwen results](mederr525/README.md) · [Team instructions](mederr525/README.md#team-quick-start)

Public course research repository. **No project code LICENSE has been selected
or granted. No claim of first proposing paired evaluation is made.**
See [license status](LICENSE_STATUS.md) before reusing project code.

## Evaluate your own model

[Constrained GPT Responses adapter](adapters/gpt_responses.py) · [Team instructions](docs/paired_quickstart_zh.md#gpt-统一调用). Use the same request format for MEDEC-MS and the 525-pair supplement. The adapter previews pending counts by default. Add `--execute` to enable paid requests.

[Download the MEDEC-MS Paired inputs](data/MEDEC-MS-Paired/README.md) · 1,485 pairs across validation, test and train. [中文快速上手](docs/paired_quickstart_zh.md)

Score one split at a time. Use `test` for 269 pairs, `train` for 960 or `validation` for 256. Supply your own predictions in the [submission format](docs/external_evaluation.md).

```bash
python3 scripts/download_data.py --split test
python3 -m evaluation.benchmark score --split test --a local/my-model/test/a.jsonl --b1 local/my-model/test/b1.jsonl --output local/my-model/test-report
```

The download verifies the pinned upstream CSV. Scoring reconstructs the reference in memory and checks every prompt against the public files. The original no-split commands still use prepared validation directories.

Use the [external evaluation guide](docs/external_evaluation.md) to export
blinded prompts, run any model independently and score raw JSONL predictions.
The CPU scorer supports either track alone, paired model comparisons and SVG
reports. Keep the original response text and completion status.

```bash
python3 -m evaluation.benchmark --help
```

See [A2 constrained localization](docs/a2.md) for the separate Qwen replication protocol.

## Research question

Does an LLM discriminate medical correctness, or does a high localization score
partly reflect selection of plausible error locations? We evaluate whether a
model updates its judgment when the author-annotated medical error is repaired.
The evidence describes outputs, not a proven internal shortcut-learning mechanism.

## Evaluation framework

1. **Counterfactual paired detection (A):** independently locate the error in the
   erroneous note and return `NONE` for its author-reference repair. Report
   localization, corrected release, both-correct rate and conditional target
   persistence. Invalid responses remain failures in full denominators.
2. **Suspicion score evaluation (B1-fix):** score every segment in full context on
   an integer 0–100 scale. A repair should change target suspicion appropriately.
   These are self-reported scores, not calibrated probabilities or the original
   A-task internal confidence. The formal protocol uses a fixed one-based JSON
   object grammar; syntax constraints can affect content scores.
3. **Normalized suspicion:** `p_i = s_i / sum(s)`. Retain absolute scores as well
   as relative shares. Normalize only nonzero vectors. An all-zero vector has
   **undefined** normalized weights, never an imputed uniform distribution.
   Compare target shares only when both versions are nonzero and separately
   report all four zero/nonzero transitions for every case.

B2 canonical answer-sequence likelihoods, C1 function/position baselines and the
case-specific threshold Oracle are **auxiliary**. Internal probabilities are not
required for the core black-box metrics. B1-fix's particular local constrained
decoder must not be assumed equivalent to every API's structured output mode.

## Dataset

We use [MEDEC-MS](https://github.com/abachaa/MEDEC), pinned to commit
`e9173f861b39706946b6a127394992c00535b1e3`, not MEDEC-UW. Of 574 validation
records, 319 contain an annotated error. Structural reconstruction retained 256:
37 records failed on internal blank lines, 19 on text rejoining, and 7 on
unnumbered/malformed lines. Exclusion does not establish a clinical annotation
error. The 255 originally clean validation records are not the paired negatives.

Each of the 256 erroneous records is paired with its author-provided repair by
replacing the annotated sentence. Conservative blood-pressure unit merging
affected 108 cases and 139 boundaries; full input hashes and the fixed case IDs
are retained. B1-fix maps A's zero-based indices to one-based display IDs.
The author-reference repair is **not an independently clinically certified gold
standard from our team**. This is a selected exam-derived validation subset, not
a representative hospital population. No test-set evaluation is claimed.

Five author categories are retained: Diagnosis (69), Management (131), Treatment
(18), Pharmacotherapy (26), Causal Organism (12). These labels are not C1's
separately derived discourse-function labels.

MEDEC-MS is covered by the upstream CC BY 4.0 statement; see
[data access and attribution](data/README.md) and [data notice](DATA_NOTICE.md).
The paired input release includes adapted public MEDEC-MS text for both versions.
Answer keys for the expansion, free-form outputs, UW data and private records are excluded.

## Qwen2.5-Instruct · 1,485 matched cases

On the 269-pair test split, 32B located more errors than 72B (171 vs. 111).
When both versions had to be correct, 72B passed 64 pairs and 32B passed 14.
The three splits agree on the PSR ranking, with 72B highest, followed by 14B, 32B and 7B.

![Qwen localization, both-correct rate and paired separation by split](results/qwen2.5/comparison.svg)

[Full results and CPU replay](results/qwen2.5/README.md) · [Summary CSV](results/qwen2.5/summary.csv) · [Numeric paired records](results/qwen2.5/pairs.jsonl)

## Original four-model validation · 256 matched cases

**72B led both paired metrics despite the lowest error localization rate.**
14B located 161 errors but released only 28 repairs. 72B located 98 errors
and released 180 repairs. The ranking depends on what the evaluation rewards.

| Qwen2.5-Instruct | Localization | Repair release | Both correct (BCR) | Paired separation (PSR) |
|---|---:|---:|---:|---:|
| 7B | 39.45% | 35.94% | 6.64% (17) | 8.98% (23) |
| 14B | 62.89% | 10.94% | 6.25% (16) | 28.91% (74) |
| 32B | 62.50% | 12.89% | 7.42% (19) | 23.44% (60) |
| 72B | 38.28% | 70.31% | 24.22% (62) | 33.59% (86) |

![Localization and release compared with paired outcomes](figures/four_models.svg)

- **BCR** requires a correct location and a separate NONE decision on the repair.
  A2 constrained generation produced 2,048 valid answers. All 2,045 previously
  parseable first-line answers agreed with A2 in this sample.
- **PSR** requires the erroneous target to strictly outrank every other segment
  across both B1-fix versions. Ties fail. An all-zero repair can pass.
  This retrospective ranking measure assumes comparable scores across versions.
  A high repair score can still pass, so PSR cannot establish actual release.
  A2 and B1-fix use different prompts. Normalized weights are supplementary.

Replay the table from [numeric records](results/README.md) on CPU with Python 3.10+.

```bash
python3 scripts/replay_four.py
```

The historical inference wrapper covers 7B and 32B. The A2 adapter supports
all four sizes. The 14B and 72B B1 generation jobs are not packaged here.

## Historical two-model results · free generation

| Metric | Qwen2.5-7B-Instruct | Qwen2.5-32B-Instruct |
|---|---:|---:|
| Error localization — strict | 39.45% (101/256) | 47.66% (122/256) |
| Error localization — first-line | 39.45% (101/256) | 62.11% (159/256) |
| Corrected release | 35.94% (92/256) | 12.89% (33/256) |
| Paired accuracy — first-line | 6.64% (17/256) | 7.03% (18/256) |
| Target persistence — first-line | 63.37% (64/101) | 66.04% (105/159) |
| Raw suspicion paired win rate | 52.1% | 59.2% |
| Normalized suspicion paired win rate | 51.5% (n=130) | 57.9% (n=152) |
| Normalization coverage | 50.8% (130/256) | 59.4% (152/256) |

**First-line scoring is a post-hoc sensitivity endpoint.** It does not replace
the strict result. A32 had 103 strict invalid outputs versus one first-line
invalid output. Scores and relative weights answer different questions.
Normalization subsets differ across models; their conditional means are not a
strict common-case model comparison.

The reported C1 function/position model reached 239/256 (93.4%) in internal
case-grouped five-fold CV. It predicts positions when an error is known to exist,
has no `NONE` mechanism, lacks external validation and still needs human function
review. Its per-case predictions/features are unavailable locally. This is not
full error-detection accuracy and does not prove that LLMs use these shortcuts.
C2 has 25 review candidates and **no completed formal benchmark inference**.

## Numeric examples

Full clinical text is intentionally fetched independently from the official
dataset; see [examples](docs/examples.md). No narrative is embedded here.

| Case / model | Target raw score: error → repair | Target share: error → repair | Interpretation |
|---|---:|---:|---|
| ms-val-40 / 32B | 100 → 85 | 1 → 1 | Absolute suspicion drops; relative share does not. |
| ms-val-26 / 32B | 100 → 0 | 1 → undefined | Repair becomes all-zero, not a zero normalized probability. |
| ms-val-425 / 32B | 100 → 0 | 1 → 0 | Target share drops while another segment retains nonzero suspicion. |

## Reproducibility

Python 3.10+ is required. Core statistics and tests use the standard library.

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m unittest discover -s tests -v
python scripts/reproduce.py --output local/recomputed.json
python scripts/plot_summary.py --output local/figures
```

### A. Recompute without new inference

`results/records/` contains reviewed numeric-only A predictions and complete
B1-fix vectors. The preceding replay verifies point estimates exactly against
`results/summaries/point_estimates.json`. The original reported confidence
intervals are retained separately with their actual seeds. No GPU/model is
loaded by these commands. See [reproduction details](docs/reproduction.md).

### B. Reconstruct official inputs and run models separately

```bash
python scripts/download_data.py --output local/upstream/MEDEC
python scripts/prepare_data.py --official-repo local/upstream/MEDEC --output local/data_a7
python scripts/prepare_b1.py --a7-dir local/data_a7 --output local/data_b1
```

These commands fetch only public MS train/validation data into ignored local
storage and verify the frozen source/input hashes. Official data is not committed.
For GPU execution use Python 3.10 and the historical versions in
`requirements-gpu.txt`, obtain the specified Instruct model revisions independently,
and submit through Slurm. For example, after replacing the model-path argument:

```bash
srun --gres=gpu:1 python scripts/run_inference.py --experiment a --model 7b --data-dir local/data_a7 --model-path /path/to/Qwen2.5-7B-Instruct --run-dir local/a7_new --execute
srun --gres=gpu:1 python scripts/run_inference.py --experiment b1_fix --model 32b --data-dir local/data_b1 --model-path /path/to/Qwen2.5-32B-Instruct --run-dir local/b1_32b_new --execute
```

Use `--help` for all arguments. Omitting `--execute` only materializes a fresh
private run. A32 requires a verified local weight-integrity receipt and an
80GB-class GPU under its archived runner. B1-fix runs training smoke before
formal inference. Run directories must not exist, preventing overwrite.
GPU loading/execution of release wrappers is **not newly tested in this CPU-only
preparation**. Resource requests, model availability and recorded CUDA versions
remain environment requirements; no universal one-command GPU guarantee is made.

B2 and C1 cannot currently be replayed from their reported aggregate percentages.
No invented implementation or synthetic per-case reconstruction is provided.

## Layout and provenance

See [source mapping](provenance/source_map.json) and
[adaptation notes](docs/adaptations.md). See the concrete
[verification scope and outstanding items](docs/publication_status.md).
`evaluation/legacy/` preserves executed
source snapshots; it is not a collection of equally endorsed protocols. Initial
50-case A0, failed B1 array/pilot outputs and abandoned code remain outside this
release. The formal B1 protocol is **B1e_constrained**, not the failed array run.

## Limitations and citation

See [limitations](docs/limitations.md) and the
[Chinese research report](docs/research_report.md). Main limitations include
selection/exam-source bias, author-reference uncertainty, public-data exposure,
high score discreteness, zero-conditioned normalization, output-protocol effects,
post-hoc analysis, two models from one family, and unvalidated C1 generalization.

References:

1. Ben Abacha et al. 2025. [MEDEC](https://aclanthology.org/2025.findings-acl.1159/), Findings of ACL.
2. Zhang and Beheshti. 2026. [Toward Better Assessment of LLMs' Performance in Clinical Error Detection](https://proceedings.mlr.press/v340/zhang26a.html), MLHC/PMLR 340.

Paired clinical evaluation and Both-Correct Rate have prior work; we do not claim
these existing metrics as original inventions. See `CITATION.cff` for repository
citation metadata. No paper author list or author order has been established;
the collective software metadata does not establish either. The repository is
published without a project code LICENSE, while MEDEC attribution remains intact.
