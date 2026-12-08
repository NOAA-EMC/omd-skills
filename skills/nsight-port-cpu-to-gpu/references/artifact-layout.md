# Porting artifact layout

New runs retain `config.json`, `progress.json`, `skill_feedback.json` and
`env.sh` in `.nsight-ai-port/`. Put newly authored verification scripts under
`checks/`. Continue to use `profiles/{problem_id}/round_N/` for profile evidence.
Put verification logs under `logs/` and summaries under `reports/`, grouped by
problem, round and (for logs) kernel. Never move files from an existing run;
use the exact paths already stored in its config and state.

Use `scripts/artifact_layout.py` to reserve each new output. It encodes each
context component as a readable prefix plus the full SHA-256 of the original
UTF-8 identifier, so spaces, slashes and similar spellings remain distinct.
The helper rejects escaping paths, allocates a new `attempt-NNNN` directory
without overwriting, and prints the absolute output path. Set `SKILL_ROOT` to
the absolute path of the installed `nsight-port-cpu-to-gpu` skill directory.
For example:

```sh
log_path=$(python3 "$SKILL_ROOT/scripts/artifact_layout.py" --root .nsight-ai-port \
  --kind logs --problem "$problem_id" --round "$round_id" \
  --kernel "$kernel_id" --filename correctness.log)
```

Write only the intended output to the returned file; retain the exact path in
state and reports. The root `artifact-manifest.json` is version 1 and contains
an `artifacts` array with `kind`, original `problem`, `round`, `kernel`,
`attempt` and relative `path`. The helper serializes reservations with a lock
and atomically replaces the manifest. A crash may leave an unlisted reserved
file; do not overwrite or delete it. Report it and preserve it for inspection.
A missing or corrupt manifest on a legacy run is not grounds to rewrite state;
report corruption and use the recorded legacy paths. The manifest indexes
artifacts; it never replaces checks, hashes or freshness verification.

For each check record the executed backend (Serial, OpenMP, GPU) and outcome.
Record a missing GPU run as **not verified**, not as a passing GPU result.
When ChiefPort is available, findings can be searched by session and through its
shared catalog; search relevant findings for each kernel and assess applicability.
If unavailable, report that the search was skipped and continue unless the user
requires it.
