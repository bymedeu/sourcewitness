# CMake investigation workflow

The development CLI can now coordinate an existing CMake project rather than only inventorying files.
This workflow is currently Linux-only, requires Clang and CMake/CTest 3.21+, and uses the existing delegated
resource boundary. It executes explicitly trusted project build scripts and tests from an isolated source copy.
The copy protects ordinary audit-only operation; it is not a complete execution sandbox.

## Run

Create a configuration file outside the target:

```toml
depth = "deep"
execution = "tool-assisted"
modification_policy = "audit-only"
compile_jobs = 1
tool_seconds = 120
wall_seconds = 1800
```

Within an environment with an established cgroups v2 delegation:

```sh
sourcewitness audit /path/to/project \
  --config /path/to/config.toml \
  --workflow cmake \
  --tool clang-analyzer \
  --sanitizers \
  --trust-target \
  --cgroup-parent /sys/fs/cgroup/DELEGATION \
  --output /tmp/sourcewitness-project-audit
```

The output must be a new directory outside the target. `--sanitizers` is optional.
`clang-analyzer` is the CMake workflow's default analysis when no `--tool` is given.
Other compilation-context choices are `warnings` and `clang-tidy`.
The command returns 3 because agent semantic investigation remains unfinished, even when the deterministic
pipeline completes. Inspect `pipeline.status`, recorded stages and `test_suites` in audit.json.

Replace `audit` with `plan` to record proposed stages, selected tools, dependencies and prerequisites
without running any target command, making a source copy or establishing an execution boundary.
Planning does not require `--trust-target` or `--cgroup-parent`. Source-only settings and a missing root
CMakeLists.txt appear as blockers. A plan is not evidence that any proposed stage has executed.

## What the workflow does

1. Checks the resource boundary and creates a bounded source copy, retaining a file-hash manifest.
2. Configures a fresh Debug build with Clang and an exported compilation database.
   Collects configuration-specific target/source/dependency maps through the CMake File API.
3. Builds with explicit parallelism and runs existing CTest cases serially.
4. Parses CTest's JUnit artifact, preserving failed, passed, skipped and missing-test outcomes.
5. Analyzes each translation unit with its actual include paths, definitions, language standard and working directory.
6. Optionally builds and tests a separate instrumented configuration, then repeats failing instrumented cases.
7. Checkpoints JSON, Markdown and SARIF after stages and verifies copied source files still match the original target.

Static diagnostics stay candidates. A source-located runtime diagnostic can be recorded as reproduced;
repeated execution is explicitly not independent agent verification. Production reachability, impact,
false positives and root-cause review still need the agent.

## Practical constraints

- Root CMakeLists.txt and Unix Makefiles generator are required. No arbitrary preset or toolchain-file support yet.
- FetchContent acquisition is disabled; acquire approved dependencies separately before execution.
  This setting does not prevent arbitrary project code from using the network.
- Unsupported compiler flags produce blocked translation-unit tasks instead of silently approximating context.
  Response files and compiler plugins are unsupported.
- External sources outside the copied workspace are rejected. Directory symlinks need a future explicit policy.
- Generated files may differ from normal production builds. Debug results do not establish Release behavior.
- Storage is checked between stages; there is no hard aggregate disk quota.
- Per-command output is bounded separately from output artifact sizes. Source copies and logs remain local unless
  you explicitly publish them. Review artifacts for private data before sharing.
- Existing external agent processes remain outside the command runner's resource boundary.
- Target integrity compares the snapshot's included file set, contents, modes and recorded link destinations.
  Excluded directory names (recorded in source_snapshot) and empty-directory metadata are outside that claim.
  This is a before/after check, not an atomic filesystem snapshot of a concurrently edited tree.

The original frame-stream example demonstrates a multi-file project whose ordinary tests pass but whose
instrumented tests identify a defect. The sample example is a correct control. These are development fixtures,
not evidence of effectiveness on independently maintained real-world projects.

See cmake-integration-results.json for actual measurements. Broad model/host evaluation is still pending.
See build-maps.md for map provenance, dependency semantics and read-only parsing of existing replies.

## Reproduce the installed-CLI integration

On Linux with Clang, Make, CMake/CTest and delegated systemd user services, build a wheel and install it
into a fresh virtual environment. From this checkout run:

```sh
python3 -m pip wheel . --no-deps --wheel-dir /tmp/sw-wheels
python3 -m venv /tmp/sw-pilot
/tmp/sw-pilot/bin/python -m pip install --no-deps /tmp/sw-wheels/sourcewitness-*.whl
systemd-run --user --wait --pipe --collect \
  --unit=sourcewitness-pilot-verification \
  --property=Delegate=yes --property=CPUQuota=70% \
  --property=MemoryMax=1G --property=TasksMax=128 --property=RuntimeMaxSec=900 \
  --working-directory="$PWD" \
  /usr/bin/env -u PYTHONPATH /tmp/sw-pilot/bin/python \
  scripts/cmake_integration.py /tmp/cmake-integration-results.json
```

Use new temporary paths if these already exist. CPUQuota=70% caps this service at 0.7 CPU equivalent;
the toolkit's shared child boundary takes 80% of that effective capacity. These original fixtures are
explicitly trusted. The runner verifies baseline and instrumented outcomes, correct-control behavior,
executable file modes, failed configure/build, missing tools and no tests. It invokes the installed
console command rather than importing source modules. The JSON summary excludes raw source and local paths.

The inactive template docs/ci/cmake-integration.yml.example defines a manually dispatched workflow for
a self-hosted runner labelled sourcewitness-cgroups with the above prerequisites. It has not been enabled
or executed on GitHub: the publishing credential lacks workflow scope (#32). Once authorized publishing
is available, install it under .github/workflows/cmake-integration.yml. The committed evidence is from
the actual local delegated-service run. Ordinary portable CI does not claim to validate OS enforcement.

## Outcome semantics

`pipeline.status` is `completed` when selected checks finish without test failures,
`completed-with-test-failures` when completed checks observe failing tests, and `partial` when requested
work is blocked, timed out or lacks executed test coverage. Baseline setup/build failures and unavailable
prerequisites have explicit failure/blocked states. Top-level audit status remains partial while agent
semantic investigation is unfinished. Actual per-stage and per-suite records are authoritative.
