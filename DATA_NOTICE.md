# MEDEC-MS attribution and data scope

Source: https://github.com/abachaa/MEDEC
Frozen data revision: e9173f861b39706946b6a127394992c00535b1e3.
Upstream README states CC BY 4.0 for this work:
https://creativecommons.org/licenses/by/4.0/ .

Attribution: Asma Ben Abacha, Wen-Wai Yim, Yujuan Fu, Zhaoyi Sun,
Meliha Yetisgen, Fei Xia, Thomas Lin. MEDEC: A Benchmark for Medical Error
Detection and Correction in Clinical Notes. Findings of ACL 2025,
pp. 22539–22550. https://aclanthology.org/2025.findings-acl.1159/ .

MS train and validation source CSVs are fetched independently, not bundled.
The pinned MEDEC-MS directory contains these data CSVs and no additional
file-specific license override was observed in the inspected directory listing.
The upstream license statement, source URLs and modification description are
retained; this is not an independent assessment of all upstream provenance rights.

Project modifications: structurally select 256 erroneous validation records;
pair each with the author's corrected sentence; conservatively merge explicit
blood-pressure unit fragments on both versions; record zero-based frozen IDs;
map B1-fix display IDs to one-based keys. Numerical exports remove all narrative,
author correction text, free-form explanations, hosts, paths and generation tokens.

MEDEC-UW needs pre-approval and a DUA. No UW data, hospital data, private
clinical notes or restricted clinical materials are included or fetched.
Publication of case IDs and reviewed numeric results was explicitly approved by
the project owner on 2026-12-08. The [paired dataset](data/MEDEC-MS-Paired/DATA_LICENSE.md) additionally distributes the six reviewed MEDEC-MS prompt files, including reference repairs, for validation, test and train.
