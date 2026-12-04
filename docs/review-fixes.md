# Scanner review corrections

Reviewed base: `e5b5696`, branch `feat/compare-compiledb-rating`.
Fixes are developed on `fix/scanner-review`, one issue per commit. Issue closure follows regression validation and publication on main.

## Issue #1 — compiler output arguments

Changed: locate the source from the database file field, remove dependency/output arguments regardless of source order, validate operands, and select Clang for the Clang analyzer.
Verified: 11 compile-database tests passed, including source-before-dependency-flags and missing-operand regressions.
Limits: response files and joined output options are explicitly unsupported; arbitrary launcher/toolchain adaptation remains future work. No compiler command was executed by these regression tests.

## Issue #2 — inventory completeness

Changed: reject non-directory targets, record directory traversal and file-read errors, and return a partial scan when any occur. Reports retain structured error paths and the schema describes them.
Verified: scan/discovery and full-suite regressions include a portable injected traversal failure and regular-file target rejection. The independent real permission-denied probe is also rerun on this Linux host.
Limits: this records encountered filesystem errors; it does not guarantee a transactionally consistent view of a concurrently changing repository.

## Issue #3 — compilation representation preference

Changed: accept command objects containing both representations and prefer the validated arguments array. Invalid or empty preferred arrays still fail validation rather than falling back silently.
Verified: regression with conflicting command/arguments definitions selects the arguments array; the independent both-fields probe passes.
Limits: command-string dialect handling is tracked separately in issue #5.

## Issue #4 — database-relative working directories

Changed: relative working directories are normalized against the directory containing the compilation database before lookup, include estimation or rating. Native absolute paths remain unchanged.
Verified: source lookup from an unrelated process directory and the independent source-rating probe pass.
Limits: a database from another operating system still needs an explicit path-mapping policy; no foreign filesystem mapping is inferred.

## Issue #5 — Windows command strings

Changed: native Windows command strings use CommandLineToArgvW with explicit ownership/cleanup; POSIX commands retain shlex. A Windows database command string on a POSIX host is rejected with instructions to supply an arguments array, rather than silently corrupting paths.
Verified: the portable dialect/rejection regression passes locally; native quoting/backslash round trips are exercised by Windows CI, not claimed from this Linux host.
Limits: cross-platform database replay still needs explicit path mapping; unmatched quoting is rejected, and command strings are parsed but never executed by the loader.

## Issue #6 — scan comparisons

Changed: comparisons expose header-estimate, coverage and database-selection changes. Scans persist a deterministic fingerprint of retained compilation contexts, so external database flag changes are visible even when the source snapshot and file-level rating do not change. Volatile scan duration is ignored.
Verified: source-only regressions change an external include path, then a compile definition; both differences are detected, while duration-only changes remain unchanged.
Limits: fingerprints cover the retained database entries, not semantic equivalence of differently spelled compiler options or discarded build configurations.

## Issue #7 — documentation cleanup

Changed: removed target/user-machine identifiers from current scanner documentation, corrected obsolete exclusions of header estimates and scan-diff, and separated historical externally reported measurements from current reproducible fixture checks. Unsupported timing-cause attribution was removed. Usage and schema documentation describe the new failure/context behavior.
Verified: documentation search confirms the removed identifiers are absent from current docs; code/metadata checks pass. Historical commits were not rewritten.
Limits: historical remote measurements are not independently re-executed by this pass and do not establish complete toolkit acceptance.

## Completion record — 2026-12-04

All seven issues are closed as completed after merge through PR #8:
https://github.com/bymedeu/sourcewitness/pull/8

Merge commit: `901a4c6ebafeebac8a600df224a9316677a9bbad`.
Verified code revision: `37ead07db82897ef839cb6b1d5a49759c947af7e`.
All ten portable CI jobs passed (Linux/Windows/macOS unit/schema/package checks and four POSIX CMake scan checks):
https://github.com/bymedeu/sourcewitness/actions/runs/47359096501

| Issue | Correction commit | Completion |
| --- | --- | --- |
| [#1](https://github.com/bymedeu/sourcewitness/issues/1) | `b8a6022` | Compiler argument ordering/output regression fixed |
| [#2](https://github.com/bymedeu/sourcewitness/issues/2) | `8e600b1` | Partial traversal and target validation fixed |
| [#3](https://github.com/bymedeu/sourcewitness/issues/3) | `ac45369` | Preferred argument representation fixed |
| [#4](https://github.com/bymedeu/sourcewitness/issues/4) | `0beec1a` | Relative compilation directories fixed |
| [#5](https://github.com/bymedeu/sourcewitness/issues/5) | `d271d10` | Native Windows parsing and explicit foreign-host rejection verified |
| [#6](https://github.com/bymedeu/sourcewitness/issues/6) | `ae8aea2` | Header/context scan differences fixed |
| [#7](https://github.com/bymedeu/sourcewitness/issues/7) | `37ead07` | Current documentation anonymized and reconciled |

The corrected scanner suite contains 100 tests. Local Linux validation passes with one native Windows test
appropriately skipped; Windows CI executes the native parser tests. Six separate source-only review probes
also pass locally; foreign Windows command strings now fail explicitly on POSIX rather than being corrupted.
The original external target measurements were not independently rerun.

## Remaining toolkit upgrades

Native host/model evaluation, broader compiler-option support, full execution isolation, resource-pressure handling, held-out evaluation and the overall v0.1.0 acceptance criteria remain unfinished. These corrections do not certify target correctness.

Further compatibility work includes explicit command-dialect selection for Windows/MSYS producer differences and unified alias lookup for standalone tool-command helpers. The source-only scanner fixes do not validate or publish separate in-progress CMake execution work.
