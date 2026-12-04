# SourceWitness

Evidence-driven software investigation for coding agents. C++ first.

**Development preview: 0.1.0.dev1. The requested v0.1.0 acceptance criteria are not yet met.**

SourceWitness supplies portable engineering skills and a dependency-free Python CLI for repository inventory,
source scanning with compile-database coverage rating, audit planning, evidence ingestion, finding deduplication,
Markdown/JSON/SARIF reporting, diagnostic parsing, evaluation scoring and explicitly trusted Linux execution
under delegated cgroups.
Your coding agent performs semantic investigation; the CLI does not contain a model.

## Quick start

Requires Python 3.11+ and a Python packaging environment.

```sh
git clone https://github.com/bymedeu/sourcewitness.git
cd sourcewitness
```

From the checkout:

```sh
python3 -m venv .venv
.venv/bin/python -m pip install .
.venv/bin/sourcewitness doctor
.venv/bin/sourcewitness list-skills
.venv/bin/sourcewitness audit examples/sample --output /tmp/sourcewitness-sample-audit
```

The audit returns exit **3** because inventory and planning leave semantic review unfinished.
It creates `audit.json`, `audit.md` and `audit.sarif`. Exit 0 means the requested command completed;
2 means invalid input or I/O failure; 3 means blocked/partial work; 4 means an executed command failed or timed out.
No external analysis tool or model API key is required for these commands.

```sh
.venv/bin/sourcewitness install-skills /tmp/sourcewitness-skills
```

Load `/tmp/sourcewitness-skills/audit-repository/SKILL.md` in your existing coding agent and ask:
**Audit this repository.** The skill defaults to Deep, repository-wide, comprehensive objectives and audit-only.
Host-native automatic discovery is not yet verified. Installation refuses an existing destination.

## Current capabilities

- 46 portable entrypoints: the 45 requested specialist domains plus an audit router.
- Deterministic `scan` command: generic build-tree exclusion, language/role classification, compile-database
  detection and merging, realpath-canonicalized coverage rating and Markdown/JSON reports.
- Four distinct investigation-depth plans, domain options and source-only procedures.
- Strict TOML validation, root-cause fingerprints and explicit verification status.
- Diagnostic command builders for Clang warnings/analyzer, clang-tidy and Cppcheck.
- Experimental Linux cgroup runner with shared serialization, CPU/memory/pid caps, timeout and descendant cleanup.
- Deterministic task scheduler tested with simulated workers; no native agent dispatch.
- Checkpointed CMake build/test/analysis workflow using actual compilation context and an optional instrumented build.
- Configuration-specific CMake target/source maps with explicit unresolved dependencies; read-only `build-map` command.
- Original multi-file C++ fixture and correct-control integration experiments.

See [architecture](docs/architecture.md), [usage](docs/usage.md), [compatibility](docs/compatibility.md),
[resource controls](docs/resources.md), [CMake workflow](docs/cmake-workflow.md), [acceptance ledger](docs/acceptance.md), and [development report](docs/development-report.md).
Detailed [installation](docs/installation.md), [tool evidence](docs/tool-matrix.md),
[issue roadmap](docs/roadmap.md) and [implementation log](docs/implementation-log.md) are kept separately.

## Important limits

The default bootstrap execution is source-only. Deep describes agent investigation depth, not a claim
that the inventory CLI has reviewed code. No findings never proves correctness.
Tool execution needs explicit trusted-target authorization and a verified delegated cgroup.
The runner is **not a security sandbox**. Do not execute unfamiliar repositories through it directly.
Windows/macOS enforcement, complete cross-session supervision, automated pressure monitoring, integrated
FuzzTest/Mull/coverage, held-out model evaluation and GitHub publication are unfinished.
No universal agent/model compatibility or effectiveness improvement is claimed.
