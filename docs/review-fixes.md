# Scanner review corrections

Reviewed base: `e5b5696`, branch `feat/compare-compiledb-rating`.
Fixes are developed on `fix/scanner-review`, one issue per commit. Issue closure follows regression validation and publication on main.

## Issue #1 — compiler output arguments

Changed: locate the source from the database file field, remove dependency/output arguments regardless of source order, validate operands, and select Clang for the Clang analyzer.
Verified: 11 compile-database tests passed, including source-before-dependency-flags and missing-operand regressions.
Limits: response files and joined output options are explicitly unsupported; arbitrary launcher/toolchain adaptation remains future work. No compiler command was executed by these regression tests.

## Remaining toolkit upgrades

Native host/model evaluation, broader compiler-option support, full execution isolation, resource-pressure handling, held-out evaluation and the overall v0.1.0 acceptance criteria remain unfinished. These corrections do not certify target correctness.
