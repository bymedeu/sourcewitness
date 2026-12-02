# fuzz-testing: investigation options

Options: harness review; structured generation; crash reproduction; minimisation.

## Quick

Select one high-risk operation or contract. Inspect its implementation and immediate caller.
Record a concrete question and either one supported candidate or why the evidence is insufficient.

## Standard

Follow the selected operation through callers and dependencies. Include normal, boundary and failure behavior.
Use an existing relevant test or inexpensive tool where authorized; distinguish covered from unexamined paths.

## Deep (default)

Separate setup from per-input execution; bound allocations and reset global state; ensure inputs reach meaningful logic; retain crash artifacts and exact binary.

Trace the contract across module boundaries, including constructors/setup, state mutation and cleanup.
Compare the contract with existing tests and specifications. Perform this targeted experiment where applicable:

**Reproduce one saved crash before minimization and convert it into a regression.**

Challenge reachability and the oracle; investigate contrary evidence. Search related implementations for the same
root cause after confirmation. Record inspected paths, unsupported assumptions and residual uncertainty.

## Exhaustive

Extend Deep with additional state combinations, input sizes or toolchains selected from the domain options.
Use a second verification pass and an independent oracle or bounded model where applicable.
Checkpoint before budget exhaustion; report exactly which additional paths remain unexplored.
Exhaustive never implies mathematical completeness.

## Domain-specific traps

A noncompiling harness is not a fuzzing campaign. Do not promote an observation into a verified defect until its contract and impact are established.

## Evidence deliverable

Record revision, configuration, input, expected relation, observation, tool version when used,
termination reason, reproduction command and evidence limitations. If no execution was authorized,
provide complete source-level reasoning or retain the item as a candidate.

## Harness selection and isolation

Rank targets using four separate questions: can external input reach this code, how rich is its input grammar,
what state must be initialized, and what independent outcome can detect incorrect behavior? A low-level parser
with a clear length contract can be a better first target than an entire application with expensive startup.
Inspect existing harnesses before introducing another one. Record which production validation layers the harness
bypasses: a crash on a state production code cannot construct needs a different impact assessment.

Use a new build directory for sanitizer instrumentation. Do not mix TSan with ASan in one build. MSan requires
instrumented dependencies to make uninitialized-read claims reliable. Avoid suppressing reports merely to keep
fuzzing; first determine whether setup, dependencies or the target caused the report.

The per-input function must reset mutable state, bound input-derived allocations, avoid process termination for
ordinary malformed inputs, and not retain pointers into the engine's transient input buffer. Treat leaked state
across iterations as a harness defect until production reachability is understood.

## Choose the actual campaign

| Option | Preparation | Evidence to retain |
|---|---|---|
| Existing harness evaluation | Trace input bytes to production operations | Reachable functions and validation omitted |
| Coverage-guided byte fuzzing | Valid small seeds plus malformed/truncated examples | Engine version, flags, runs, coverage and termination |
| Structured fuzzing | Generator respecting essential structure | Constraints, shrinking behavior and excluded inputs |
| Property fuzzing | Independently justified relation | Property assumptions and smallest falsifying example |
| Crash reproduction | Original binary, flags and artifact | Repeated failure and symbolized stack |
| Corpus minimization | Separate copy of existing corpus | Before/after sizes and preserved coverage |
| Regression generation | Stable input and expected public behavior | Test fails before correction and passes afterward |

Do not put expected answers or defect labels inside a held-out target snapshot. Preserve corpus provenance and
license information. Resumption must keep binary identity, engine version and instrumentation compatible;
otherwise begin a new campaign and label its measurements separately.

## Depth decisions

Quick: inspect one harness for reachability and reset behavior; do not imply a campaign ran.
Standard: compile one appropriate existing harness and run a bounded smoke campaign, if authorized.
Deep: select critical targets from repository data flow, inspect oracle independence, run complementary structured
or coverage-guided campaigns, reproduce actual failures and search related parsing/state operations.
Exhaustive: expand seeds, dictionaries, configurations and state transitions; measure whether coverage growth
has plateaued before allocating more budget. Preserve all unfinished targets on exhaustion.

The shipped real integration script demonstrates seeded crash reproduction only. It is not a replacement
for the campaign planning, minimization and resumability functionality described here.
