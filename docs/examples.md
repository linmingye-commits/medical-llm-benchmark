# Text-free real-case examples

The measured records are in ../results/examples_numeric.json. Reconstruct clinical
text from the independently obtained official dataset, respecting DATA_NOTICE.md.
The original source cases are not shortened or rewritten into fabricated notes.

| Case / model | A first-line error / repair | B1-fix target scores | Target relative shares |
|---|---|---|---|
| ms-val-40 / 32B | 4 / 4 | 100 / 85 | 1 / 1 |
| ms-val-26 / 32B | 8 / 8 | 100 / 0 | 1 / undefined (repair all-zero) |
| ms-val-425 / 32B | 6 / 5 | 100 / 0 | 1 / 0, another segment remains nonzero |

B1-fix displayed original A IDs plus one; mappings are saved in data/. These
examples demonstrate different measurements, not a causal explanation of A's
internal decisions. The narrative-bearing private report is deliberately excluded
from this first public candidate despite MS's upstream CC BY statement.
