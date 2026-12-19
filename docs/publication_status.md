# Public release scope — 2026-12-08

The project owner approved public publication of this reviewed code/document
snapshot and numeric-only case records on 2026-12-08. No project code LICENSE,
paper author list or author order has been selected. MEDEC's original data
license and attribution are retained.

CPU checks completed:

- Twelve unit tests for parsing boundaries, ID mapping, paired denominators,
  duplicate/missing detection, score types, ties, relative weights and zero states.
- Exact replay of A, B1-fix, normalized/zero-state and threshold-Oracle point estimates.
- Replayed the executed A scoring audit, including its 2000-resample intervals;
  the complete model/mode statistics matched the historical audit.
- Downloaded the two pinned public MS CSVs with TLS verification; both source
  hashes and all ten rebuilt A7 artifact hashes matched their frozen values.
- Reconstructed formal B1-fix task bytes matched the historical SHA256.
- Materialized A7, A32, B1-fix 7B and B1-fix 32B in new private CPU directories;
  validated inputs and parsed the resulting Python sources without loading models.
- Regenerated two SVG summaries from existing numerical results.

Publication introduces no new inference, training or changes to historical results.
GPU wrapper execution is not validated by the preceding CPU checks. The A32
runner requires a separately verified local model `integrity_receipt.json`;
the receipt-generation program is not available in the included source snapshots.
Original B1 raw-score bootstrap intervals are preserved, but the complete
narrative-bearing analysis archive is required for their original pipeline.
The latest normalization-bootstrap program, B2 executed code/token likelihoods,
and C1 feature/fold/OOF implementation are still missing from available files.

The [paired input release](../data/MEDEC-MS-Paired/README.md) includes adapted public MS narratives. Raw free-form outputs remain excluded. The owner approved
publication of reviewed case IDs and numeric records. Missing auxiliary files
remain disclosed above and can be added later. No individual paper byline or
project-wide code license is implied by this release.
