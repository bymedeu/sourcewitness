---
name: fuzz-testing
description: "Fuzz testing for C++ repository investigations; activate for harness review; structured generation; crash reproduction; minimisation."
license: Apache-2.0
---

# fuzz-testing

## Inputs and activation

Use for harness review; structured generation; crash reproduction; minimisation. Required: repository scope and the question or observed behavior.
Optional: pinned revision, specification, existing evidence, execution authorization and budget.
Prerequisites: readable scoped sources; tool execution additionally requires verified aggregate resource enforcement and appropriate isolation.

## Defaults and options

Default depth is **Deep**, scope is the repository, and modification policy is audit-only.
Select one or combine these domain options: harness review; structured generation; crash reproduction; minimisation.
Objectives: fuzz testing plus any encountered critical correctness or security issue.
Source-only reasoning works without tools. Tool-assisted uses existing authorized tooling;
experimental mode may create reproducers only in an isolated workspace. Fixes require an explicit request.

## Procedure

Separate setup from per-input execution; bound allocations and reset global state; ensure inputs reach meaningful logic; retain crash artifacts and exact binary.

Read [domain investigation](references/investigation.md) for depth-specific evidence and experiments.
Record inspected symbols, callers, assumptions and unresolved dependencies. Do not equate file inventory with semantic review.

## Outputs and verification

Produce candidate records with title, path, category, root cause, preconditions, expected and observed behavior,
severity, confidence, verification status, evidence, and limitations. Keep demonstrated defects separate from engineering suggestions.
Attempt to disprove each candidate. Label a second pass by the same agent self-verification.
Never claim independence without a distinct reviewer. Invoke finding-verification for consequential candidates,
variant-analysis after a confirmed root cause, and audit-reporting for consolidation.

## False positives and failure handling

A noncompiling harness is not a fuzzing campaign.
Missing tools, build failures or exhausted budgets must become blocked or partial tasks with a next action.
Do not silently reduce investigation depth. If a necessary contract is unavailable, state the uncertainty.

## Resources and limits

Source-only work needs no compiler. Experiments consume the shared CPU, memory, disk and wall-time budget;
never launch unrestricted builds or nested workers. Begin with one expensive tool process.
This skill supplies an investigation method, not proof or an autonomous model runtime.
