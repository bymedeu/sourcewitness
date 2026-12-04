# Source-only scanner: capabilities and evidence

The scanner inventories a directory, records exclusions and read failures, classifies C/C++ sources and headers,
loads compilation databases, and estimates inventory coverage. It does not execute recorded commands or perform
semantic review. A 100/100 inventory rating is not a software-quality or correctness score.

## Current behavior

- Build trees are excluded using CMake/Ninja/Meson markers; name and symlink exclusions are recorded.
- Compilation databases may use arguments, command, or both; arguments take precedence. Relative working
  directories are relative to the database location. Native Windows command strings use the Windows parser;
  Windows strings on POSIX require an arguments array rather than guessed path interpretation.
- Coverage counts inventoried database-listed files. Database files inside excluded trees and outside the root
  are recorded separately. Uncompiled translation units are grouped by top-level directory.
- Header estimates use recorded include-path prefixes and are explicitly approximate, not preprocessor coverage.
- A scan is partial when its inventory limit is reached or a read/traversal error occurs. A file target is invalid.
- scan-diff reports file, target, status, rating, header estimate, coverage and retained compilation-context changes.
  Volatile duration is ignored. Context fingerprints do not establish semantic equivalence of compiler options.

## Reproducible project evidence

The repository's original examples/compile-db-sample fixture has two translation units and one header.
Portable CI configures it with CMake on Linux/macOS, exports a genuine compilation database, runs the source-only
scanner and checks the resulting inventory and estimates. Unit tests cover the corresponding data contracts,
including partial/error paths. Native Windows parsing is checked on Windows CI, not inferred from POSIX tests.

The earlier branch recorded a ten-job successful CI run at code revision
0345ef257f583e228d52c9888b31964011f9c191:
https://github.com/bymedeu/sourcewitness/actions/runs/47123021725
That is historical evidence for that revision; current corrections require their own checks.

## Historical externally reported measurements

Earlier implementation sessions reported a separate large C++ checkout with 3,641 inventoried files,
455 translation units, 271 headers and two compilation databases containing 677 entries. With the later
exclusion policy, 446 database-listed files were matched, three generated files were reported under an excluded
build tree, and nine inventoried translation units lacked recorded commands. The include-prefix approximation
reported 268 of 271 headers reachable. These external measurements were not independently rerun during the
current correction pass. Target and user-machine identifiers are omitted.

Reported warm durations were approximately 1.5-2.6 seconds and reported cold durations approximately
33-112 seconds. Their causes were not established by controlled profiling, so no specific attribution to
antivirus, caching or algorithmic cost is claimed. They are historical observations, not a performance guarantee.

## Remaining upgrades

- Semantic review and evidence verification through real host/model workflows.
- Compiler response files, launchers, broader option handling, and explicit cross-platform path mapping.
- Actual dependency/preprocessor coverage instead of header-prefix estimates.
- Incremental/resumable scans and stronger consistency for concurrently changing trees.
- Independent real-project measurements with complete reproducible environment and licensing/provenance records.
- In-source build policy: root-level build markers cannot exclude the root without also excluding sources.

The scanner milestone does not close the overall toolkit release acceptance criteria. See review-fixes.md for
issue-specific corrections and remaining limitations.
