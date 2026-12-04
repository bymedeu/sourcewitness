# Development self-audit

Single-agent development and adversarial self-review; no independent AI reviewer was used.

Confirmed defects corrected:

1. Linux memory.max normalizes to page boundaries. Exact byte readback initially rejected valid enforcement.
   Limits are now rounded down before application. Real integration rerun passed.
2. cgroup.kill completes asynchronously. Returning immediately left transient live descendants.
   The runner now waits for populated=0 with a bounded cleanup deadline; real nested-child test passed.
3. An arbitrary directory could initially mimic control files. Boundary construction now requires the kernel
   cgroup hierarchy and v2 controller metadata; an ordinary-directory regression test rejects it.
4. Reingesting verified evidence for an existing candidate initially preserved the unverified record.
   Deduplication now promotes evidence-bearing verified status and preserves status history; regression test passes.
5. Source evidence could initially be a string instead of the schema-required array. Type validation and regression added.
6. Concurrent sessions could select different parent boundaries. A per-user locked registry now rejects a second
   live parent; its concurrent-process validation remains incomplete.

Unsuccessful experiments: initial tests needed installed package/PYTHONPATH; first real execution failed on memory
readback; second failed on asynchronous cleanup. Both resource failures led to fixes rather than weaker assertions.
A disposable PyYAML 6.0.2 install attempted a source build on Python 3.14; it was cancelled. Schema validation uses
prebuilt dependencies only. No global dependencies or compilers were changed.

See real-integration-results.json for measured outcomes. The benchmark is a noisy synthetic smoke test, with no
warmup or optimization comparison, and must not support performance claims. Static diagnostics remain candidates
until separately verified. A seeded null dereference was additionally self-verified by complete source reasoning.

Original release blockers (see later issue-driven evidence below): shared-session stress tests; Windows backend; true untrusted-code sandbox;
pressure monitoring; disk limits; broad fixtures and held-out evaluation; real host/model testing; FuzzTest/Mull/coverage
integration; advanced adapters; complete schemas; secret/dependency scanning; native host installers; issue publication;
state migration/resume; and more domain-specific skill evaluation. The full requested initial release is not complete.

Portable CI subsequently passed all six configurations (Linux/Windows/macOS, Python 3.11/3.14) at
code revision c1e1207411b798bc0432453b9425e6e587892579. Windows first exposed an incorrect test assumption
about short versus canonical temporary paths; the assertion now compares resolved paths. The analyzer command
also now uses os.devnull rather than a hardcoded POSIX path. The earlier failed/cancelled runs remain visible.

Complexity investigation identified long dispatch and resource-control functions. These remain maintainability
debt, not demonstrated correctness defects. The project-specific hook profile reports complexity signals and
excludes only intentional defect specimens from the static-analysis gate; product examples still pass it.

## CMake workflow checkpoint

Implemented and unit-tested source snapshots, compilation context parsing, structured CTest outcomes, and
checkpointed pipeline orchestration. Found and corrected a resource-policy verification race by holding the
execution lease while applying/read-checking the policy. Queue waits now have a deadline. Separated log bounds
from artifact size limits so linked executables are not accidentally restricted to log-size budgets.

The first frame-stream experiment stopped in a standard-library bounds assertion. The original fixture was
adjusted to exercise its raw-buffer path, retaining the same deliberately omitted length check; this allowed
the optional instrumented build to exercise the intended regression scenario. This is a development fixture
change, not a correction or modification to an external project.

Static results are not auto-promoted to verified findings. Repeat test execution records same-worker evidence
and is never described as independent verification. Full semantic investigation and host evaluation remain open.

## Issue-driven implementation and self-review

All assessed workstreams are tracked in roadmap.md, with code changes recorded before implementation and
actual evidence retained per issue. PR #33 merged the corrected CMake pilot and read-only planning; PR #35
added configured build maps; PR #37 added memory-limit evidence and genuine cooperating-session tests;
PR #39 fixed a reproduced false unchanged result after adding a source file. Each implementation PR passed
both push and pull-request portable matrices before merge. Main's implementation merge is
87648ffffb007099010c58779a91216864ab7c1d. Completed issues: #9–#13, #31, #34, #36 and #38.

The final suite has 150 cases with platform-specific skips. Genuine installed CMake integration after the
corrections passed under a verified shared quota; one original seeded defect reproduced and the correct control
yielded zero findings. Kernel counters measured shared CPU usage, inherited membership, one bounded OOM kill,
conflicting-parent rejection and timeout cleanup. These are local Linux integration outcomes, not model
effectiveness measurements. Four SARIF samples passed a pinned official OASIS schema; its content is not bundled.
A separate clean offline wheel install exercised the documented core commands and verified installation
of all 46 packaged skill entrypoints; it did not evaluate their semantic effectiveness.

Failed attempts remain part of the record: GitHub rejected the new active workflow because the available OAuth
credential lacks workflow scope; its exact configuration is an inactive template under #32. A packaging attempt
using the system Python found no pip; subsequent fresh-wheel builds used the dedicated packaging environment.
No global packages, credential permissions or compiler configuration were changed.

Remaining work is open under #14–#30 and #32: symbol/caller maps, richer build contexts, native hosts and models,
risk-driven plans, broader tool campaigns, verification lifecycle, profiling integrity, complete supervision,
isolation, resumability/publication, held-out evaluation, specialist-skill assessment and full release acceptance.
These fixes do not close those workstreams or certify target correctness. See implementation-log.md and the
individual evidence JSON files for detailed changes, measurements and residual limits.
