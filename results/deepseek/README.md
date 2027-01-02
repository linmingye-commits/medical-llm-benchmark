# DeepSeek models on 1,485 MEDEC-MS pairs

On the 269-pair test split, DeepSeek-V4-Pro had the higher localization (69.14%), while DeepSeek-V4.1-Flash had the higher BCR (21.93%) and PSR (56.88%).

[Summary CSV](summary.csv) · [Split reports and intervals](metrics.json) · [Paired numeric records](pairs.jsonl) · [Replay script](replay.py) · [Sources](sources.json)

## Scope

The 269-pair test split is the primary replication. The validation split
informed metric development; the 960-pair train split is supplementary. The
validation predictions are the 2026-12-16 DeepSeek run, re-scored offline;
test and train predictions were generated on 2027-01-02.

Each model answered 5,940 requests across the three splits (1,024 validation,
1,076 test and 3,840 train). The separate 525-pair MedErrBench supplement adds
2,100 requests per model and is reported in
[mederr525/deepseek_summary.csv](../../mederr525/deepseek_summary.csv).

Models: `deepseek-flash` (DeepSeek-V4.1-Flash-1214) and `deepseek-v4-pro`
(DeepSeek-V4-Pro-0813). The 525-pair supplement uses the same model
IDs and the same A/B1 protocols. See the [data notice](../../DATA_NOTICE.md)
for source attribution.

## Test · 269 pairs

| Model | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR | Invalid A / B1 answers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek-V4.1-Flash | 59.11% | 43.87% | 21.93% | 40.25% | 72.57% | 56.88% | 17.84% | 0 / 1 |
| DeepSeek-V4-Pro | 69.14% | 23.79% | 17.10% | 45.16% | 66.17% | 47.96% | 18.96% | 1 / 0 |

## Validation · 256 development pairs

| Model | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR | Invalid A / B1 answers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek-V4.1-Flash | 55.08% | 46.88% | 26.17% | 34.75% | 70.70% | 53.12% | 16.80% | 0 / 0 |
| DeepSeek-V4-Pro | 63.28% | 28.91% | 17.97% | 45.06% | 69.53% | 51.56% | 13.67% | 0 / 0 |

## Train · 960 supplementary pairs

| Model | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR | Invalid A / B1 answers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek-V4.1-Flash | 60.00% | 41.25% | 23.23% | 36.28% | 70.54% | 54.37% | 16.98% | 3 / 1 |
| DeepSeek-V4-Pro | 66.88% | 23.23% | 15.42% | 44.39% | 70.62% | 52.08% | 15.83% | 1 / 0 |

## Pooled · 1,485 pairs

| Model | Location | Release | BCR | Persistence | PWR | PSR | Reverse PSR | Invalid A / B1 answers |
|---|---:|---:|---:|---:|---:|---:|---:|---:|
| DeepSeek-V4.1-Flash | 58.99% | 42.69% | 23.50% | 36.76% | 70.94% | 54.61% | 17.10% | 3 / 2 |
| DeepSeek-V4-Pro | 66.67% | 24.31% | 16.16% | 44.65% | 69.63% | 51.25% | 16.03% | 2 / 0 |

## Protocol and validity

Each version and task used an independent request with the original blinded
user prompt. A used a strict function enum containing the legal zero-based
segment IDs and `NONE` (protocol label `constrained`); the enum value inside
the function arguments was used as the raw answer. B1 used a strict function
JSON schema with one-based keys and integer scores from 0 through 100
(protocol label `json_schema`); the function arguments JSON string was used
as the raw answer. Thinking mode was disabled because the API does not allow
a forced named tool call in thinking mode. Sampling used service defaults and
the output budget was 4,096 tokens.

The GPT group used a forced custom tool with a regular-expression grammar and
a `constrained` B1 label; the Qwen group used local masked decoding. The
DeepSeek B1 label and interface therefore differ from those tables, so
cross-model comparisons also reflect these differences.

Invalid A decisions receive no credit. Invalid B1 pairs remain recorded and
are counted in the `Invalid A / B1 answers` column. PSR uses all pairs,
counting invalid B1 pairs as failures. Confidence intervals are in
`metrics.json`; the tables report point estimates from single runs.

## Offline verification

Run from the repository root with Python 3.10+ and a fresh output file.

```bash
python3 results/deepseek/replay.py --output local/deepseek-replay.csv
diff -u results/deepseek/summary.csv local/deepseek-replay.csv
```

Each row of `pairs.jsonl` contains a split followed by the two model entries.
Each entry is `[A_error, A_repair, B1_error, B1_repair]`. Decision codes are
0 for NONE, 1 for the target and 2 for another location; invalid answers are
null. Each score vector puts the target first and sorts the remaining values
independently. Case IDs, original positions, request IDs, raw replies and case
text are excluded.
