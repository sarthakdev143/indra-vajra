# Datasets

`009/stage1_verified_trajectories.jsonl` is the original, immutable, private 126-row training snapshot. See [audit](../reports/009/README.md). Each row has `task_id`, `entry_point`, `prompt`, `chosen_code`, `rejected_code`, `is_rescue`, `rescued_by`. Null, blank and unverified alternatives are not preference labels. Do not execute stored code.

New cohorts get their own numbered folders, provenance and hashes. Record model revision, sampling and verification protocol, and group/family splits. Store grade traces separately. Never mix a new precision/backend into the old cohort or put blind checks in training inputs.
