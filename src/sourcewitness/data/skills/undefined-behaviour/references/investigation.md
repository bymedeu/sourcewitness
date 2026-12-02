# undefined-behaviour: investigation options

Options: arithmetic; object model; sequencing; casts.

## Quick

Select one high-risk operation or contract. Inspect its implementation and immediate caller.
Record a concrete question and either one supported candidate or why the evidence is insufficient.

## Standard

Follow the selected operation through callers and dependencies. Include normal, boundary and failure behavior.
Use an existing relevant test or inexpensive tool where authorized; distinguish covered from unexamined paths.

## Deep (default)

Determine promoted operand types before arithmetic; distinguish lifetime start from allocated storage; identify the exact standard rule violated.

Trace the contract across module boundaries, including constructors/setup, state mutation and cleanup.
Compare the contract with existing tests and specifications. Perform this targeted experiment where applicable:

**Evaluate a concrete expression at its representable limits with suitable instrumentation.**

Challenge reachability and the oracle; investigate contrary evidence. Search related implementations for the same
root cause after confirmation. Record inspected paths, unsupported assumptions and residual uncertainty.

## Exhaustive

Extend Deep with additional state combinations, input sizes or toolchains selected from the domain options.
Use a second verification pass and an independent oracle or bounded model where applicable.
Checkpoint before budget exhaustion; report exactly which additional paths remain unexplored.
Exhaustive never implies mathematical completeness.

## Domain-specific traps

Unsigned wraparound and implementation-defined behavior are not automatically UB. Do not promote an observation into a verified defect until its contract and impact are established.

## Evidence deliverable

Record revision, configuration, input, expected relation, observation, tool version when used,
termination reason, reproduction command and evidence limitations. If no execution was authorized,
provide complete source-level reasoning or retain the item as a candidate.
