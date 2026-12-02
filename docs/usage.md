# Usage

`sourcewitness doctor` reports environment constraints. `list-skills`, `list-profiles`, `list-tools` and
`capabilities` describe available packaged methods or executable detection; detection is not execution proof.

```sh
sourcewitness plan /path/to/target --output /tmp/witness-plan
sourcewitness audit /path/to/target --config config.toml --output /tmp/witness-audit
sourcewitness ingest /tmp/witness-audit/audit.json candidates.json
sourcewitness report /tmp/witness-audit/audit.json --format markdown
sourcewitness report /tmp/witness-audit/audit.json --format sarif
sourcewitness issue-preview /tmp/witness-audit/audit.json --repository OWNER/REPO
```

A minimal config is `depth = "deep"` followed by `execution = "source-only"` on another line.
Select objectives with `objectives = ["correctness", "numerical"]`. Packaged profiles cover all four depths.
Audit outputs must be outside the target. Ingest expects a JSON array of candidate records; see schemas/finding-v1.schema.json.
Only explicit evidence-bearing verification records enter the verified section. The importing caller is responsible
for the truth of that evidence: normalization is not independent verification. Regenerate reports after ingestion.

`tool-command clang-analyzer source.cpp` prints argv, without executing it. `parse-diagnostics TARGET LOG` imports
Clang-style diagnostics as unverified candidates. `run-trusted` requires an existing Linux cgroup delegation and
`--trust-target`; see resource documentation. Tool-assisted audits require an explicit configuration plus
`--tool clang-analyzer --trust-target --cgroup-parent /sys/fs/cgroup/DELEGATION`.

`evaluate experiment.json` scores explicit known/predicted IDs and manually adjudicated matches.
No GitHub writes, model requests, native subagents, automated fixes, comparison or resume commands ship yet.
