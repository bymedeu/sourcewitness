# SourceWitness 0.1.0-dev.0

An experimental development preview, **not completion of the planned v0.1.0 release**.

Includes 46 portable C++ investigation entrypoints, a dependency-free Python CLI, bounded source inventory,
deterministic source scanning with compile-database coverage rating, partial audit plans, finding normalization/deduplication,
Markdown/JSON/SARIF, explicit adjudication scoring, simulated dependency scheduling and trusted Linux cgroup execution.

Scanner v1 (development preview): `sourcewitness scan` inventories a source tree read-only, excludes build trees
by generic markers with transparent reporting, classifies files by language and C/C++ role, auto-detects and merges
compile databases, and emits a coverage rating that canonicalizes Windows 8.3 short paths and case. v1.1 reports
database files under excluded trees separately from the rating, groups uncompiled translation units by directory,
approximates header reachability from recorded include paths, adds `scan-diff`, writes reports as UTF-8 on every
platform, and scans a real CMake-generated compile database in portable CI on Linux and macOS. Executed against
a real large C++ checkout (an external C++ checkout): 3,641 files, two merged databases, rating 100/100 under v1.1
semantics (three Qt-generated files in an excluded tree reported separately), header reachability 268/271, warm
scans 1.65-1.68 s. Acceptance record: docs/scanner-v1.md.

Executed: 25 unit tests; skill metadata/reference and YAML checks; config/finding schema validation;
fresh-wheel installation; real Clang analyzer/ASan/libFuzzer reproduction; CMake/CTest sample;
correct control; failed compiler invocation; timeout and nested process cleanup; aggregate fractional CPU experiment;
five synthetic benchmark samples. Exact results are in docs/real-integration-results.json.

No model-based effectiveness evaluation or native host discovery was executed. Windows enforcement,
Mull/FuzzTest/coverage adapters, hostile-target sandboxing, pressure monitoring, disk quotas, broad held-out evaluation,
fully automated audit orchestration and GitHub issue publication remain unfinished. See the 35-item acceptance ledger.

The bootstrap audit returns partial status deliberately. Semantic investigation requires your coding agent.

Portable CI passed Linux, Windows and macOS with Python 3.11 and 3.14:
https://github.com/bymedeu/sourcewitness/actions/runs/46958856081
These checks validate the portable core, not unimplemented operating-system enforcement backends.
