# Tool integration evidence

Installed executable detection, command-builder tests and actual integrated execution are distinct evidence.
Versions below are those genuinely exercised locally, not promised support ranges. All original fixtures are
development examples; no effectiveness result on a held-out real-world corpus is claimed.

| Integration | Actual evidence | Limits / remaining work |
| --- | --- | --- |
| CMake / CTest 4.4.4, Clang 23.1.1 | Installed copied-source baseline, serial build/tests, failure configurations, actual compilation context and instrumented reruns on Linux under verified shared limits | Root CMakeLists.txt, Unix Makefiles, existing dependencies; presets/toolchains and arbitrary flags unfinished |
| CMake File API codemodel 2.11 | Actual baseline/instrumented target maps, dependent test/library and source membership; read-only CLI output/schema validation | Build relationships can be transitive; no symbol/caller analysis; older/newer versions not all exercised |
| Clang Static Analyzer 23.1.1 | Genuine diagnostic parsing, original defect/correct controls and per-translation-unit context execution | Static diagnostics remain candidates until evidence-based verification |
| Compiler warnings | Real invalid-source failure plus command reconstruction regressions | Selected Clang flags only; no GCC/MSVC campaign claim |
| AddressSanitizer | Real seeded defect detection and repeated CTest reproduction | No proof of memory safety or production reachability |
| UndefinedBehaviorSanitizer | Combined ASan/UBSan CMake configuration compiled and executed | No separate UBSan-only seeded-defect campaign yet |
| libFuzzer | Original harness compiled and seeded crash reproduced in an earlier bounded experiment | Sustained campaigns, minimization, resumability and FuzzTest integration unfinished (#20) |
| clang-tidy / Cppcheck CLI adapters | Command builders and parser unit tests | Genuine CLI campaign execution not recorded; developer-hook Cppcheck execution is separate evidence |
| Mull | No compatible integrated execution | Compiler/toolchain matching and execution remain #21 |
| Coverage, Google Benchmark/profilers, FuzzTest | Catalogued; integrated campaigns unfinished | Synthetic timing smoke data does not establish a benchmark/profiling integration |
| Other static/dynamic/formal tools | Detection/catalogue only unless explicitly stated in tool-inventory.json | No working adapter claim; requires command/version/platform validation |

The resource runner genuinely verified cooperating sessions, descendant inheritance, fractional aggregate CPU
time, memory-limit events, timeouts and cleanup on Linux cgroups v2. This does not establish Windows/macOS
enforcement, dynamic pressure scheduling, whole-host supervision or a sandbox. See resources.md for exact scope.
Optional delegated-runner CI remains an inactive template pending #32; portable CI does not validate OS enforcement.
