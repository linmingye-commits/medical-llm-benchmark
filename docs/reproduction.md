# Reproduction and verification scope

## Numeric replay (no model)

From the repository root, run:

```bash
python3 -m unittest discover -s tests -v
python3 scripts/reproduce.py --output local/recomputed.json
python3 scripts/plot_summary.py --output local/figures
```

The 1024 A records use canonical strict/first-line answers only. The 512 B1
records are case-pairs with both integer vectors and their frozen target index.
No response is imputed from aggregate percentages. The original B1-fix records
all have complete valid vectors; this dataset does not demonstrate missingness
handling for every possible future model.

Point estimates are checked exactly. Original reported NumPy bootstrap intervals
are preserved in results/summaries/ with seed metadata. The release does not
claim that another RNG implementation reproduces their bit patterns or stream
order. The complete original B1 analysis/plotting code is retained under
evaluation/legacy/b1_analysis/ for use with a separately obtained full private
archive and its recorded environment. It is not run directly on the redacted
numeric-only release because it also expects private narrative-bearing files.
The original normalization-bootstrap script was not located; only its reported
intervals and the independently reproducible point estimates are provided.

## Official input reconstruction

```bash
python3 scripts/download_data.py --output local/upstream/MEDEC
python3 scripts/prepare_data.py --official-repo local/upstream/MEDEC --output local/data_a7
python3 scripts/prepare_b1.py --a7-dir local/data_a7 --output local/data_b1
```

prepare_data executes the unchanged A7 preparer in a fresh private directory,
checks every declared frozen artifact hash, and refuses any overwrite. B1
reconstruction is compared with the complete historical formal task SHA256,
including request IDs, printed IDs, prompt text and metadata. These are stronger
checks than merely matching 256 case names.

On this macOS host, Python's default CA configuration failed certificate
verification. The download succeeded with `SSL_CERT_FILE=/etc/ssl/cert.pem`
pointing to the system trust bundle. Configure a trusted CA bundle if needed;
TLS verification must remain enabled. Both downloaded CSV SHA256 values and
all ten rebuilt A7 artifact hashes matched. Final B1 task bytes also matched.

## GPU rerun

Install requirements-gpu.txt in a compatible Python 3.10/CUDA environment.
Obtain both pinned Instruct weights independently. Config files preserve model
revision and generation settings but deliberately omit private weight locations.
Call scripts/run_inference.py --help for the real CLI. It materializes archived
code/data privately; only --execute starts subprocesses that load a model, and
execution requires a Slurm job. B1 smoke runs before formal inference.

The release wrapper changes path/phase plumbing, not the original A scoring or
B1 parser/grammar. A32's baseline_7b path contains only the official template
hash reference, not synthetic or reconstructed baseline predictions. It is not
used for model-result comparison. Original GPU runner fingerprints omit the old
job.sbatch filename because the entry point is now this wrapper.

No GPU execution is performed in publication preparation. The adaptations must
be GPU-validated before claiming a fresh rerun succeeds. No weights are bundled.

## Missing auxiliary reproducibility

The executed A scoring-audit implementation can additionally rescore both raw
run directories without any inference. It preserves strict and first-line
endpoints separately, tests ASCII/newline boundaries, and uses paired-case
bootstrap with seed 20261206. After obtaining complete private A run directories:

```bash
python3 evaluation/legacy/a_scoring_audit/stage_a.py --a7 local/a7_new --a32 local/a32_new --out local/a_audit_new --bootstrap 2000
```

The output must be a fresh directory outside both inputs. It contains raw text,
local paths and supplementary statistics, so it must remain ignored. The
historical A7/A32 GPU runners keep their original strict parsers; the later
ASCII audit supplies the portable scoring endpoint. Their Unicode-digit edge
behavior must not be conflated, although recorded strict counts agree here.

B2 candidate likelihoods/token records and its executed scripts, C1 OOF
predictions/folds/feature code, and the latest normalization-bootstrap program
were not found in the available local materials. Their report-level numbers
are labeled as transcribed. They cannot be reproduced from aggregate rates;
no executable surrogate is offered as their historical implementation.
