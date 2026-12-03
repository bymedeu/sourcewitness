# Scanner v1 acceptance

Scanner v1 (branch `feat/compare-compiledb-rating`, development preview) is a deterministic, source-only
scan command: generic marker-based build-tree exclusion with transparent reporting, per-file language and
C/C++ role classification, compile-database detection, strict loading and merging, and a coverage rating
whose path canonicalization resolves symlinks, case differences and Windows 8.3 short names. It was built
against a real large C++ checkout of github.com/esa/stng and stays target-agnostic in code: no target
names, paths or heuristics appear in `src/` or `tests/`.

## Acceptance

| # | Requirement | Outcome | Evidence |
|---|---|---|---|
| 1 | Scan completes on the real target quickly, source-only and read-only | pass (warm) | Repeated full scans 1.65-1.68 s (wall_seconds 1.5-1.7). Worst cold run 72.9 s: first-read I/O of ~5,700 inventoried+skipped files on this host (antivirus/cold cache), not algorithmic work — the identical driver measured create 1.53 s warm. Target snapshot unchanged before/after (audit convention; scan never writes to the target). |
| 2 | Build trees excluded generically and transparently | pass | Real run recorded 4 build trees excluded by marker (`build`, `build-release`, `build-windows/build/Debug`, `build-windows/build/Release`, each `CMakeCache.txt`) and 4 cache/name exclusions (`.git`, `.cache`, `docs/__pycache__`, `src/gui/.cache`). No target-specific name is hardcoded; unit tests cover all five markers. |
| 3 | Inventory classification correct | pass | Real run: 3,641 files, 455 translation units, 271 headers (.hh counted after the header-suffix set was extended with .hh/.ipp/.tpp/.inl); top languages ems 1761, html 602, cc 455, hh 264, md 186, js 168. 39 oversized/symlinked files listed in `skipped`. |
| 4 | Compile-database comparison + rating with path canonicalization | pass | Merged 2 detected databases (677 entries, 449 unique files, 2 duplicates, 228 alias spellings — the same file compiled under different configs/spellings). The root database spells paths in Windows 8.3 short form (`C:/Users/AMADEO~1.HEA/...`) while the scan walks long paths; all resolved via realpath canonicalization. Rating 99: 446 matched, 3 missing (Qt-generated `qrc_*.cpp` inside an excluded build tree), 0 external. 9 inventory translation units have no recorded command (8 benchmark sources, 1 GUI widget test). |
| 5 | CLI scan command with scan.json/scan.md and documented exit codes | pass | Real target: exit 0, status complete. Sample project (2 files, no database): exit 0, rating null, "unrated" limitation present. Unit tests cover partial (limit) exit 3 and invalid input exit 2 (missing explicit database, output inside target). |
| 6 | Full suite and skill validation pass | pass | 74 unit tests OK (1 skip: symlink creation unavailable on this Windows host), `validate_skills.py` reports 46 skills, 0 errors. Python 3.14.10, Windows. |
| 7 | Target-agnostic code, read-only target | pass | `git diff main...HEAD` contains no target names/paths in code or tests; the real target was only read. This document records aggregate measurements and file paths of a public repository. |

## Real run record

Environment: Windows 10 host, MobaXterm Git Bash, Windows Python 3.14.10, checkout of github.com/esa/stng
at commit 0caf956b48f0. Commands executed from the repository checkout (`PYTHONPATH=src`, module CLI):

```sh
python -m sourcewitness.cli scan <target> --output <output-dir>   # real target
# -> exit 0, status complete, wall_seconds 72.87 (cold run; warm repeats 1.65-1.68 s)
python -m sourcewitness.cli scan examples/sample --output <output-dir>
# -> exit 0, status complete, rating null (unrated), 2 files
```

Real-target scan facts recorded in scan.json: revision `0caf956b48f003a1c4495137045e755f2a430271`,
snapshot `12eb73078b250b43a493b2abc22d94a1d307b3a9cf3fd8d6e486981f6ea635af`, compile databases
`compile_commands.json` and `src/gui/compile_commands.json` (both detected and rated), rating 99/100,
coverage 446/449, uncompiled translation units:

- benchmarks/encode/encode_field_edit.cc
- benchmarks/export/ems_export.cc
- benchmarks/export/rinexb_export.cc
- benchmarks/interpret/integrity_reconstruct.cc
- benchmarks/memory/workspace_footprint.cc
- benchmarks/selection/selection_filter.cc
- benchmarks/source/source_create_draft.cc
- benchmarks/source/source_save_rewrite.cc
- tests/unit/gui/widgets/decode_workspace_interpretation_serial_tests.cc

Timing spread recorded honestly: 1.66, 1.68, 1.65 (warm repeats), 33.3, 72.9 (cold runs) seconds for the
identical command and unchanged tree. The scan pipeline itself (inventory+load+merge+rate+save+markdown)
measured 1.54 s when file reads are warm.

## Independent re-verification

A second audit session re-ran the scanner on the same checkout (Windows Python 3.12.10, module CLI,
post-audit code) before merge:

- Every recorded fact reproduced exactly: revision `0caf956b...`, snapshot `12eb7307...`, 3,641 files,
  455 translation units, 271 headers, 39 skipped, the same four build-tree and four name exclusions,
  both databases detected and rated, 677 entries / 449 unique / 2 duplicates / 228 alias spellings,
  rating 99 with the same three Qt-generated `qrc_*.cpp` files missing, 0 external entries, 9 uncompiled
  translation units, exit 0 status complete.
- Timing: cold run 111.9 s (first-read I/O, consistent with the recorded cold spread); warm repeats
  2.47 s and 2.58 s, the same magnitude as the recorded 1.65-1.68 s.
- Adversarial probes confirmed fail-closed behavior: `--limit 0`/negative limits produce exit 3 partial
  scans, a nonexistent or directory `--compile-db` and an output path occupied by a file produce exit 2,
  reruns overwrite output cleanly, unicode filenames inventory correctly, and a self-scan of the tool
  repository reports the exact git HEAD revision.

Fixes produced by that audit, each committed separately:

- `toolkit_version` records the package `__version__` instead of a hardcoded string.
- Symlinked directories are no longer dropped silently; they are reported in `excluded_directories`
  with reason `symlink`. The added test skips where the host refuses symlink creation and executes on
  POSIX CI. The real target contains no symlinked directories, so its recorded facts are unchanged.
- The branch passes the CI-pinned `ruff==0.16.10 check` and `format --check`: 21 lint findings and
  5 unformatted files were fixed, and TRY004 is ignored explicitly in pyproject.toml to preserve the
  repo's uniform ValueError validation contract. 76 unit tests pass (2 symlink-creation skips on this
  Windows host).

Portable CI after the audit (run 47110982949, commit 8a5dc2f) passed all six jobs — ubuntu/windows/macos
with Python 3.11 and 3.14: 76 unit tests with the symlink-exclusion test executing on all six runners,
scan-report schema validation, Ruff lint and format, CLI smoke and wheel packaging. The first pushed run
(47110251790) failed because the new symlink test pointed at a directory inside the scan root, so runners
where symlink creation succeeds also inventoried its real file; the test now targets a directory outside
the target, which additionally verifies that nothing outside the root leaks into the inventory.

## v1.1 refinements

Post-v1 hardening changed the rating contract and added three capabilities. All numbers below are from a
re-executed scan of the same esa/stng checkout (revision and snapshot unchanged, Windows Python 3.12.10,
exit 0 status complete, wall 98.6 s cold on this host):

- Rating semantics: database files under excluded directories are reported in `missing_in_excluded_trees`
  and no longer lower the rating. The real target now rates 100/100 (446 of 446): the three Qt-generated
  `qrc_*.cpp` files inside the excluded `build-windows/build/Release` tree are reported separately, and
  `missing_from_scan` is empty.
- Uncompiled translation units are grouped by top-level directory next to the top-level directories the
  database covers (`benchmarks`, `build-windows`, `src`, `tests`): the nine uncompiled units group as
  `benchmarks 8, tests 1`, which matches the unconfigured benchmark and GUI-test targets.
- Header reachability approximation (`rating.header_coverage`, explicitly labeled an approximation):
  268 of 271 headers reachable (98.9%) via 78 under-root and 22 external include directories; the three
  unreachable headers are the `benchmarks/support/*.hh` headers of the same unconfigured benchmark
  targets. Relative include paths resolve against the recorded entry directory.
- `scan-diff` compares two persisted scan reports (files added/removed, rating and status transitions,
  newly missing/uncompiled units); exit 0 no differences, 3 differences, 2 invalid input.
- Report writes are UTF-8 on every platform: previously a cp1252 Windows host crashed with exit 2 when a
  rendered path contained characters outside that code page. Non-positive `--limit` is rejected with exit 2.
- Portable CI grew a scan job that configures `examples/compile-db-sample` with a real CMake on Linux and
  macOS (Python 3.11 and 3.14), exports a genuine compile database and asserts the produced report
  (rating 100, both translation units matched, header reachability complete). Verified in run 47123021725
  (commit 0345ef2): all ten jobs green, "compile-db-sample scan fixture verified" on all four POSIX scan
  jobs. The esa/stng checkout itself remains unscanned on POSIX because it exists only on the Windows
  host; the fixture job closes the scanner-against-real-CMake gap instead.

## Out of scope for v1

- Semantic review of any kind; the scanner inventories and compares paths only.
- Header-level coverage: a file-level compile database cannot rate headers; include-flag analysis is future work.
- Incremental or resumable scans and scan-to-scan comparison commands.
- Executing recorded compile commands (source-only by design; tool-assisted execution remains governed by the resource controls).
- Language packs beyond extension classification, and non-C++ build databases.
- In-source build handling: a build marker at the scan root itself (in-source CMake build) does not exclude
  the root — excluding it would exclude the sources too; such artifacts are inventoried transparently instead.
- A scan of the real target on POSIX: the full unit suite including the scanner tests and scan-report schema
  validation passed on Linux and macOS CI (run 47110982949), but the real-target checkout exists on the
  Windows host only, so its scan was executed there and reproduced in the re-verification above.
