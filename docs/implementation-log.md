# Implementation log and remaining upgrades

Every implementation change is tracked in a GitHub issue before modification. A commit alone does not close an issue: regression evidence and publication are required.

## CMake workflow — issue #9

Starting point: the preserved local prototype adds a copied-source CMake baseline, existing CTest execution,
compilation-context analysis, an optional instrumented configuration, repeated failure evidence and checkpointed reports.
Its recorded original-fixture experiment succeeded, but it has known commit blockers tracked in #10–#13.
The prototype is checkpointed on a development branch rather than advertised as ready for main.

Verification at checkpoint: 114 local tests ran successfully (one native Windows test skipped on Linux);
Ruff lint/format and 46 skill entrypoint checks passed. These checks do not replace the combined integration run.

Required before completion: snapshot metadata/traversal correction (#10), shared database loading (#11),
precise stage outcomes (#12), and post-integration verification (#13).

## Snapshot correction — issue #10

Changed: copies retain file metadata including executable modes; traversal errors stop the snapshot and are
reported by the pipeline as blocked. Manifests include modes and source integrity checks detect mode changes.
Validation: executable-mode and traversal-error regressions added; full local suite and formatting/lint pass.
Remaining: directory-link policy and transactionally consistent snapshots of changing source trees remain future work.

## Shared compilation loading — issue #11

Changed: the CMake workflow now uses compdb.load for format, dialect, representation preference and relative
directory handling. Execution-specific path containment, source existence, NUL checks and option validation remain separate.
Validation: relative-directory/both-representation and ambiguous-configuration regressions pass with the full suite.
Remaining: multiple commands per source require explicit future configuration selection (#15); execution currently
reports this limitation rather than silently selecting a different build configuration.

## Stage and coverage outcomes — issue #12

Changed: empty/all-skipped suites, missing artifacts, unexplained tool failures, timeouts and blocked analysis
are distinct from observed failing tests. Baseline coverage follows actual results; a failed optional build
leaves the pipeline partial. Resource-establishment failures also preserve a blocked report before any target
execution. Report text includes actionable stage reasons and is written as UTF-8.
Validation: regressions cover missing execution boundaries, empty/all-skipped suites, failed optional configuration,
normal observed test failures and partial timeout artifacts. Full local checks pass.
Remaining: broader execution environments and real project configurations are tracked separately; no complete
semantic review or successful baseline is inferred from deterministic pipeline completion.

## Roadmap tracking — issues #9–#30

All workstreams from the remaining-work assessment are recorded in GitHub with acceptance criteria and
dependency links. docs/roadmap.md indexes them. Issue bodies require a pre-implementation change log, actual
test evidence, publication references and explicit remaining upgrades. Unavailable platform/model evidence
remains open rather than being represented by mocked compatibility results.

## Installed CMake integration — issue #13

Changed: the integration driver invokes the wheel-installed console command. It adds genuine failed
configure/build, no-test, executable-script and missing-tool cases alongside the existing original
defective and correct fixtures. A manually dispatched workflow targets explicitly labelled delegated runners.
Validation: fresh wheel installation and the real Linux systemd/cgroups v2 run passed. Baseline 3/3 tests
passed; the instrumented build reproduced one defect, its rerun failed consistently, and the correct control
produced zero findings. Source contents and permissions remained unchanged. The shared child quota was
56000/100000 CPU time with verified memory.max readback. Full suite: 124 tests, one Windows-only skip.
Remaining: the optional GitHub workflow is an inactive template (see #32); other platforms, arbitrary CMake configurations,
independent verification and agent semantic review are not established by this experiment.

## Read-only planning — issue #31 (parent #17)

Self-review found that plan shared audit dispatch and could execute selected tools or a CMake campaign.
Changed: plan now records proposed steps, dependencies, selected analysis/instrumentation, prerequisites
and blockers in JSON and Markdown. It never establishes execution boundaries or starts target commands,
including when trust/execution switches are supplied. Audit dispatch retains its separate execution path.
Validation: CLI regressions exercise both workflows, explicit tools, instrumentation, source-only settings,
missing CMakeLists.txt and invalid instrumentation combinations. 128 tests pass, one Windows-only skip.
Remaining: repository-specific risk planning, symbolic maps and automatic capability-driven selection are
still open under #14/#17; these proposed stages do not claim semantic investigation has occurred.

## CI activation blocked — issue #32

GitHub rejected publication of the new workflow because the available OAuth credential lacks workflow
scope. The optional runner configuration is retained at docs/ci/cmake-integration.yml.example; it is not
an active Actions workflow. Code and real local evidence can be published independently. Activation and
an actual GitHub runner execution remain open; no credential permissions were changed.

## Verified pilot merge — issues #9–#13 and #31

PR #33 merged at dbd42dc749ff83a5948bb382b96d1c8da7a9dd83 after both push and PR matrices passed
all ten portable jobs. The linked completed issues are closed. The final installed-CLI dispatch rerun
passed in a real bounded service (22.153 seconds wall, 12.797 CPU seconds, 77 MiB peak reported by systemd).
These are integration resource observations, not performance benchmarks or a full audit-effectiveness evaluation.

## Configuration-specific build maps — issue #34 (parent #14)

Changed: the CMake workflow requests File API codemodel-v2 metadata and stores target/source/dependency maps
for each configured build. The read-only build-map command parses existing replies. Maps preserve configured
target identities, abstract/imported flags, source/generated membership, unresolved dependencies and provenance.
Reported dependencies are explicitly build relationships that can include transitive edges. Missing replies
leave an explicit blocked stage while feasible tests continue. Parsing has byte/object/item bounds.
Validation: 139 local tests pass, with one Windows-only skip; 46 skills and all shipped schemas validate.
Actual fresh-wheel CMake/CTest 4.4.4 integration with codemodel 2.11 passed under shared cpu.max 56000/100000:
both baseline and instrumented maps contain the original library, its two source files and the dependent test
target; the correct control also maps successfully. The installed read-only command and genuine maps validate
against the new build-map schema. Service observations: 21.848 seconds wall, 12.828 CPU seconds, 77.8 MiB peak.
Remaining: Windows/macOS map-parser execution awaits portable CI; generated/multi-configuration and abstract
target cases are unit-tested, not separate real external-project integrations. Symbol/caller extraction,
vendor classification and architecture reasoning remain open in #14. No model or benchmark claims follow.

## Shared-client and memory-limit evidence — issue #36 (parent #25)

Changed: the runner captures kernel memory.events deltas under the execution lease and reports a cgroup
OOM kill as failure even if its parent exits zero. It records termination reasons separately from return codes,
retains timeout semantics and surfaces the memory-limit reason in CMake stage reports. Missing/malformed
event accounting fails explicitly instead of fabricating counters.
Validation: the fresh installed package passed the real dedicated-service experiment with two simultaneous
client sessions and two nested CPU workers each. Commands serialized, actual descendant cgroup paths matched,
and a conflicting live parent was rejected. Aggregate usage was 2.513003 CPU seconds over 4.803388 wall seconds
against a 0.56-CPU quota (44 throttled periods; assertion ceiling 2.989897 CPU seconds includes 0.3 tolerance).
The bounded memory experiment recorded one oom_kill and accurately failed a parent-return-zero run.
Timeout cleanup left no descendants. The service retained CPUQuota=70% and MemoryMax=256M; it completed in
5.709 seconds with 213.2 MiB peak reported by systemd. Classification/report regressions and full checks pass.
Remaining: pressure hysteresis/admission, broader contention, Windows/macOS enforcement, disk quotas and
external-agent supervision remain open in #25. These real cooperating-process tests do not establish sandboxing.

## Snapshot file-set integrity — issue #38

Reproduced: adding a new source file after a snapshot incorrectly left unchanged=true. The old check only
visited previously recorded entries. Changed: the snapshot and integrity check share a traversal policy;
integrity compares the included file set, contents, modes and link destinations. Size changes are rejected
before rehashing. Traversal errors and new directory links invalidate the check. Documented exclusions and
empty-directory metadata remain outside the integrity claim; atomic concurrent snapshots are not provided.
Validation: addition/removal, same-byte link retargeting, directory-link, size-before-hash, traversal-error,
exclusion, mode and content regressions pass. Full local suite: 150 tests, one Windows-native skip on Linux.
The final fresh installed-wheel CMake integration also passed after both resource and integrity corrections:
three baseline passes, one reproduced instrumented defect, no correct-control findings, unchanged fixture
files/modes and complete configured maps. Real service: 23.645 seconds wall, 13.666 CPU seconds, 78.9 MiB peak,
with the same verified shared 0.56-CPU child quota. No performance-effectiveness claim is inferred.

## Publication and evidence synchronization — issue #30 remains open

Merged after successful push and PR matrices: PR #33 (dbd42dc), #35 (57f83f4), #37 (dbd7801) and
#39 (87648ff). Completed issues #9–#13/#31/#34/#36/#38 are closed. Final code revision tested by CI:
281b966076b911ba7cdea3a4bc0869f8deace26f; all six portable unit jobs and four POSIX scan jobs passed.
docs/ci-results.json records the actual run. The 150-case local suite, lint/format, all shipped schemas,
46 skill entrypoints and separate actual YAML parsing passed.

Documentation now includes dedicated installation and tool-evidence guides, updated architecture/changelog
and a reconciled machine-readable tool inventory. A new offline virtual-environment install passed version,
doctor, capabilities, skill listing/install, source-only audit and nonexecuting CMake plan commands;
installation-results.json records the wheel hash and exact code revision. Four shipped/current/real-run
SARIF samples passed jsonschema validation against a pinned official OASIS schema; its URL/hash and results
are recorded in sarif-validation-results.json. The external schema is not bundled or fetched by ordinary CI.

Still open: #14–#30 and #32. In particular no native host/model effectiveness, full state schema, held-out
evaluation, unrestricted compiler-context support or complete resource/isolation supervisor is implied.
The development preview remains incomplete; no production v1.0 or completed initial-release claim is made.
