# Changelog

## 0.1.0.dev0 — unreleased development preview

Portable C++ skills, deterministic inventory/planning, candidate evidence ingestion, reports, diagnostic
builders/parsing, simulated DAG scheduling and an experimental Linux cgroup runner. Real Clang analyzer,
ASan and libFuzzer reproduction experiments executed. Full v0.1.0 acceptance remains unfinished.

Scanner v1 (this preview): `scan` command with generic marker-based build-tree exclusion and transparent
exclusion reporting, per-file language and C/C++ role classification, compile-database detection, strict
loading and merging, and a coverage rating that canonicalizes recorded paths through symlinks, case and
Windows 8.3 short names. Evidence recorded against a real large C++ repository; see docs/scanner-v1.md.
