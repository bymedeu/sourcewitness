# Acceptance ledger

Development preview, not full v0.1.0 acceptance. Pass applies only to the stated evidence.
Scanner v1 acceptance criteria and executed evidence are recorded in scanner-v1.md.

| # | Requirement | Outcome | Evidence / limitation |
|---|---|---|---|
| 1 | Clean installation | pass | Fresh virtual environment, offline wheel install and documented CLI commands; installation-results.json. |
| 2 | Skill metadata | pass | 46 records validated, including actual PyYAML parsing. |
| 3 | Skill modes/depths | partial | Distinct procedures and task graphs; behavioral effectiveness untested. |
| 4 | Deep default | pass | Configuration and skill defaults; unit test. |
| 5 | Native agent discovery | not tested | No host-native discovery execution. |
| 6 | Generic manual usage | partial | Installed readable skill files; semantic host run not evaluated. |
| 7 | C++/build discovery | pass | Original fixture and inventory unit tests. |
| 8 | Deterministic audit | pass | Original sample inventory/report CLI executed. |
| 9 | Seeded defect evidence | pass | Real Clang analyzer plus explicit self-verification. |
| 10 | Correct fixture | pass | Correct-control static analysis executed without forced findings. |
| 11 | Static adapters | partial | Clang analyzer genuine execution/parsing; other adapters not all exercised. |
| 12 | Sanitizer | pass | Real ASan heap-buffer-overflow detection. |
| 13 | Fuzz harness | partial | Real libFuzzer seeded-crash reproduction; sustained campaign/minimization unfinished. |
| 14 | Mutation execution | blocked | Mull unavailable; compatible toolchain not provisioned. |
| 15 | Benchmark | partial | Five real synthetic samples; full measurement integrity infrastructure unfinished. |
| 16 | Missing tools | pass for CMake pilot | Installed CLI with missing prerequisites persists an accurately blocked report. Other campaigns remain incomplete. |
| 17 | Failed builds | pass | Original invalid source produces accurately classified compiler failure. |
| 18 | Timeout cleanup | pass | Real timeout and cgroup populated-state checks. |
| 19 | Aggregate CPU | pass | Three competing child processes under measured shared fractional quota. |
| 20 | Nested inheritance | pass | Bootstrap, command and descendant processes share tested cgroup. |
| 21 | Concurrent sessions | pass for cooperating Linux clients | Two simultaneous installed clients, nested workers, aggregate CPU measurement and conflicting-parent rejection executed. External-agent and hostile containment excluded. |
| 22 | Unsupported enforcement | partial | Fake delegation rejection tested; Windows/macOS actual tests pending. |
| 23 | Memory/concurrency | partial | Real memory.max/OOM event evidence and competing-session serialization passed; dynamic pressure/admission remains simulated. |
| 24 | Normalize/deduplicate | pass | Unit tests including verification promotion. |
| 25 | JSON/SARIF schemas | partial | Config/finding/scan/build-map schemas validate; four SARIF samples pass a pinned official OASIS schema (sarif-validation-results.json). Complete audit-state schema remains unfinished. |
| 26 | Issue dry-run | pass | Preview bodies and stable fingerprints unit-tested; publication not implemented. |
| 27 | Evaluation scoring | pass | Known IDs and explicit adjudication scoring tests. |
| 28 | Missing host fallback | partial | Manual packaged instructions; no actual generic-host run. |
| 29 | Single-agent operation | pass | All development and deterministic use without subagents. |
| 30 | Simulated multiworker scheduling | pass | DAG, exclusivity, pressure and admission tests. |
| 31 | Target unchanged | pass | Source-only audit and real installed CMake workflow preserve content and executable modes on original fixtures. |
| 32 | Credential isolation | blocked | No hostile-target sandbox implementation shipped. |
| 33 | README quick start | pass | Fresh wheel CLI, sample audit exit 3 and skill install reproduced. |
| 34 | Partial reports | pass | Explicit partial status, unfinished tasks and limitations. |
| 35 | Compatibility accuracy | partial | No unexecuted compatibility advertised; complete external review pending. |
