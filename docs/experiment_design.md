# Experimental design

Each original-error/reference-repair pair is shown in two independent contexts;
the model does not receive the pairing, changed position, author target or gold.
A outputs one legal zero-based ID or NONE. B1-fix scores the complete numbered
context with one-based JSON keys and a structure-only constraint, allowing every
integer 0..100 at every segment. Scores do not have to sum to 100; all-zero is legal.
No training or error-position migration is part of the completed formal core.

Report localization and corrected release independently, then both-correct rate.
Conditional persistence restricts its denominator to correctly localized errors.
For score changes use error minus repair; ties receive half credit in paired win
rate. ROC-AUC pools positive/negative target scores and is not paired win rate.
Ranks use midrank. Normalized comparisons require both totals nonzero and exact
fractional direction/tie comparison; all 256 cases still enter state transitions.

The core works with black-box answers/scores. White-box B2 and data-structure C1
are supporting checks. Paired clinical evaluation has prior art; individual
components are not presented as newly invented metrics.

## Definitions and fixed denominators

Let `N=256`, `t_c` be the frozen zero-based target for case `c`, and `a_e`,
`a_r` be the independent erroneous/reference-repaired A responses. A response
must satisfy the selected parser; invalid responses cannot satisfy an equality.

- Localization: `sum[ a_e = t_c ] / N`.
- Corrected release: `sum[ a_r = NONE ] / N`.
- Both correct: `sum[ a_e = t_c AND a_r = NONE ] / N`.
- Conditional persistence: `sum[ a_e = t_c AND a_r = t_c ] / sum[ a_e = t_c ]`.
  If the denominator is zero, report undefined rather than zero.

For B1 target scores define `delta_c=s_e(t_c)-s_r(t_c)`. Paired win is
`(number(delta>0) + 0.5*number(delta=0))/N`. ROC-AUC instead compares every
erroneous target score against every repaired target score, with half credit
for ties. These statistics have different denominators and interpretations.
Ranks use 1 for highest suspicion and the mean occupied rank for a tie.

For each nonzero vector define `p_i=s_i/sum_j(s_j)` without smoothing. Let
`C={c: sum(s_e)>0 AND sum(s_r)>0}`. Weight deltas, wins, AUC and means use
only `C`; report its exact size/coverage and all four suspicion-state counts.
An all-zero vector has no relative distribution, including when its target
score is zero. No paired relative delta is calculated across an undefined state.

The B1 Oracle uses a unique highest erroneous target score and a threshold
`tau` with `max(s_r)<tau<=s_e(t_c)`. Per-case feasible thresholds are retrospective;
scanning a single common threshold on the same cases is also exploratory,
not held-out threshold selection or a bound on every possible model behavior.

## Actual prompts and protocol versions

The full A prompt is [localization.txt](../prompts/localization.txt).
The final B1-fix template is [suspicion_scoring.txt](../prompts/suspicion_scoring.txt),
instantiated by [prepare_b1.py](../scripts/prepare_b1.py). It supplies the complete
note and every printed segment ID; it never supplies the target annotation.
The original array prefix is retained only to reproduce frozen prompt metadata,
not as the recommended formal scoring protocol. Reconstructed final input bytes
must match the archived formal SHA256 before use.
