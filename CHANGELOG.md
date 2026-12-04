# Changelog

## 0.1.0.dev1 — CMake workflow checkpoint

Added source snapshots, compilation database interpretation, CMake/CTest coordination, structured test results,
compilation-context static analysis and an optional second instrumented build with repeat reproduction.
Source integrity is checked and reports are checkpointed after stages. Resource policies are now verified
while holding the shared execution lease; queue waits are bounded. Output-log limits and artifact limits are separate.

## 0.1.0.dev0 — unreleased development preview

Portable C++ skills, deterministic inventory/planning, candidate evidence ingestion, reports, diagnostic
builders/parsing, simulated DAG scheduling and an experimental Linux cgroup runner. Real Clang analyzer,
ASan and libFuzzer reproduction experiments executed. Full v0.1.0 acceptance remains unfinished.

Scanner v1 (this preview): `scan` command with generic marker-based build-tree exclusion and transparent
exclusion reporting, per-file language and C/C++ role classification, compile-database detection, strict
loading and merging, and a coverage rating that canonicalizes recorded paths through symlinks, case and
Windows 8.3 short names. Scanner v1.1: database files under excluded trees are reported separately and no
longer lower the rating, uncompiled translation units are grouped by top-level directory, header reachability
is approximated from recorded include paths, `scan-diff` compares two persisted reports, report writes are
UTF-8 on every platform, non-positive `--limit` is rejected, and portable CI scans a real CMake-generated
compile database on Linux and macOS. Evidence recorded against a real large C++ repository; see
docs/scanner-v1.md.
