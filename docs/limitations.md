# Limitations

- Only Qwen2.5-7B/32B Instruct and a structurally selected 256-case MS validation
  subset are evaluated. No general claim about all current LLMs or hospital use.
- Author-reference repairs were not independently clinically certified by this
  team; false-alarm labels are relative to these references.
- Case selection, exam-derived scenarios, repeated validation-set exploration,
  public-data exposure, remaining fragments and encoding artifacts limit validity.
- Self-reported integer scores are highly concentrated at 0/50/100. Structured
  decoding changes generation and is not a lossless readout of A confidence.
- Relative weights are conditional on nonzero totals. Different model-specific
  subsets are not automatically a common-case comparison. All-zero transitions
  must remain visible; zero-to-zero can include missed original errors.
- A32 first-line scoring is post-hoc. It does not replace its lower strict score.
- Oracle thresholds are chosen retrospectively under a specific maximum-score
  decision rule, not an upper bound on all possible model capabilities.
- B2 evaluates a canonical answer/EOS subset; normalized q is not calibrated
  clinical belief. Its full local source/records are missing.
- C1's 93.4% is reported internal grouped CV on known-error localization, with
  no NONE mechanism, no external validation and incomplete human review. Feature
  rules were informed by this corpus. It does not establish LLM shortcut use.
- C2 has review candidates only; no validated new gold dataset or formal inference.
- Code ownership, contributor attribution and the project license need team
  confirmation. Automated safety scans are not a guarantee against all risks.
