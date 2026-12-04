# Usage

`sourcewitness doctor` reports environment constraints. `list-skills`, `list-profiles`, `list-tools` and
`capabilities` describe available packaged methods or executable detection; detection is not execution proof.

```sh
sourcewitness plan /path/to/target --output /tmp/witness-plan
sourcewitness build-map /path/to/existing/cmake-build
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

`sourcewitness scan TARGET --output DIR [--compile-db PATH] [--limit N]` inventories a source tree
read-only, auto-detects `compile_commands.json` files outside excluded build trees, merges them and writes
`scan.json` plus `scan.md` with an inventory coverage rating (0-100). Build trees are excluded by marker files
(`CMakeCache.txt`, `build.ninja`, `.ninja_deps`, `.ninja_log`, `meson-private/`), symlinked directories are not
traversed, and every exclusion is reported. Database files under excluded directories are reported in
`missing_in_excluded_trees` and do not lower the rating; genuinely absent files stay in `missing_from_scan`
and do. Uncompiled translation units are grouped by top-level directory next to the top-level directories the
database covers, and header reachability is approximated from the include paths recorded in the commands.
Explicit `--compile-db` overrides detection; a scan without any database completes unrated. Recorded paths are
canonicalized through symlinks, case and Windows 8.3 short names. `--limit` must be positive; exit 0 is a
complete scan, 3 a partial scan (inventory limit or filesystem errors), 2 invalid input (including non-positive limits). Scan outputs
must be outside the target, and the rating never claims semantic review. `scan.json` conforms to
`schemas/scan-v1.schema.json`.

`sourcewitness scan-diff BEFORE AFTER` compares two persisted scan reports: files added and removed, target
revision and snapshot changes, status and rating transitions, and newly missing or newly resolved uncompiled
translation units, header/coverage changes and database context/selection changes. Exit 0 means no differences, 3 differences, 2 invalid input. The diff is pure data over
the two reports; targets are never rescanned.

`evaluate experiment.json` scores explicit known/predicted IDs and manually adjudicated matches.
No GitHub writes, model requests, native subagents, automated fixes, audit-state comparison CLI or resume commands ship yet.

`build-map BUILD` reads existing CMake File API replies without configuring or executing the target.
The trusted CMake workflow requests and records these maps automatically. See build-maps.md for
query prerequisites, configuration-specific interpretation, budgets and incomplete symbol/caller analysis.

Relative compilation directories are based on the database parent. When both command forms are present, arguments wins. Windows command strings use the native parser on Windows; use an arguments array for a Windows database on a POSIX host.
