# Original development fixture

This is a deliberately defective, multi-translation-unit packet decoder with existing tests.
It is not a held-out evaluation target. Its include path, compile definition and C++20 requirement
exercise compilation-context preservation. The partial-input test has a weak assertion and the
parser omits a payload-length check. An ordinary test run can pass despite an out-of-bounds read;
an instrumented build should reproduce the error. No external project material is used.
