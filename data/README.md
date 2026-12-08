# Data access

Read ../DATA_NOTICE.md first. Obtain public MEDEC-MS from the official repository
using scripts/download_data.py or your own pinned checkout. Do not substitute a
cleaned third-party version when verifying byte-identical frozen artifacts.

case_ids.txt contains the fixed 256 eligible validation IDs, not narrative.
frozen_checksums.json records source CSV/input hashes. b1_id_mappings.json
contains original/display ID mappings only. Raw CSVs, tasks, gold with author
sentences, and rendered prompts belong in ignored local/ storage.

Reconstruction commands are in ../docs/reproduction.md. No UW download is made.
