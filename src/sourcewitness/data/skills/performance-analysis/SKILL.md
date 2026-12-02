---
name: performance-analysis
description: "Performance analysis for C++ repository investigations; activate for CPU; allocations; I/O; throughput; latency; regression."
license: Apache-2.0
---

# performance-analysis

## Inputs and activation

Use for CPU; allocations; I/O; throughput; latency; regression. Required: repository scope and the question or observed behavior.
Optional: pinned revision, specification, existing evidence, execution authorization and budget.
Prerequisites: readable scoped sources; tool execution additionally requires verified aggregate resource enforcement and appropriate isolation.

## Defaults and options

Default depth is **Deep**, scope is the repository, and modification policy is audit-only.
Select one or combine these domain options: CPU; allocations; I/O; throughput; latency; regression.
Objectives: performance analysis plus any encountered critical correctness or security issue.
Source-only reasoning works without tools. Tool-assisted uses existing authorized tooling;
experimental mode may create reproducers only in an isolated workspace. Fixes require an explicit request.

## Procedure

Locate representative end-to-end bottlenecks before microbenchmarks; distinguish elapsed time from CPU time; examine off-CPU waits.

Read [domain investigation](references/investigation.md) for depth-specific evidence and experiments.
Record inspected symbols, callers, assumptions and unresolved dependencies. Do not equate file inventory with semantic review.

## Outputs and verification

Produce candidate records with title, path, category, root cause, preconditions, expected and observed behavior,
severity, confidence, verification status, evidence, and limitations. Keep demonstrated defects separate from engineering suggestions.
Attempt to disprove each candidate. Label a second pass by the same agent self-verification.
Never claim independence without a distinct reviewer. Invoke finding-verification for consequential candidates,
variant-analysis after a confirmed root cause, and audit-reporting for consolidation.

## False positives and failure handling

A hot function is not automatically an optimizable bottleneck.
Missing tools, build failures or exhausted budgets must become blocked or partial tasks with a next action.
Do not silently reduce investigation depth. If a necessary contract is unavailable, state the uncertainty.

## Resources and limits

Source-only work needs no compiler. Experiments consume the shared CPU, memory, disk and wall-time budget;
never launch unrestricted builds or nested workers. Begin with one expensive tool process.
This skill supplies an investigation method, not proof or an autonomous model runtime.
