# concurrency-review: investigation options

Options: races; deadlocks; atomics; cancellation.

## Quick

Select one high-risk operation or contract. Inspect its implementation and immediate caller.
Record a concrete question and either one supported candidate or why the evidence is insufficient.

## Standard

Follow the selected operation through callers and dependencies. Include normal, boundary and failure behavior.
Use an existing relevant test or inexpensive tool where authorized; distinguish covered from unexamined paths.

## Deep (default)

Build a happens-before argument for each shared access; enumerate lock order and shutdown order; separate atomicity from compound-operation correctness.

Trace the contract across module boundaries, including constructors/setup, state mutation and cleanup.
Compare the contract with existing tests and specifications. Perform this targeted experiment where applicable:

**Force a problematic interleaving with barriers rather than sleeps.**

Challenge reachability and the oracle; investigate contrary evidence. Search related implementations for the same
root cause after confirmation. Record inspected paths, unsupported assumptions and residual uncertainty.

## Exhaustive

Extend Deep with additional state combinations, input sizes or toolchains selected from the domain options.
Use a second verification pass and an independent oracle or bounded model where applicable.
Checkpoint before budget exhaustion; report exactly which additional paths remain unexplored.
Exhaustive never implies mathematical completeness.

## Domain-specific traps

A race-free atomic sequence can still have a logical race. Do not promote an observation into a verified defect until its contract and impact are established.

## Evidence deliverable

Record revision, configuration, input, expected relation, observation, tool version when used,
termination reason, reproduction command and evidence limitations. If no execution was authorized,
provide complete source-level reasoning or retain the item as a candidate.

## Build the synchronization argument

For each shared object record its owner, readers, writers, synchronization mechanism and shutdown rule.
A lock protecting only writes does not synchronize unlocked non-atomic reads. An atomic flag does not make
surrounding non-atomic state safe unless the required happens-before relation is established.
Draw the producer's writes, publication operation, observation and consumer's reads in execution order.
For relaxed atomics, explain which invariant needs atomicity alone and which needs visibility ordering.

For locks, build a directed acquisition graph from actual nested acquisitions. Include callbacks and destructors:
code holding a lock can invoke an external operation that reenters the same object or obtains another lock.
For condition variables, state the predicate and identify every operation that can make it true. Inspect wait
loops for spurious wakeups, cancellation and destruction while a waiter still references state.

## Choose a reproducible experiment

Use barriers/latches or a controllable dependency to align threads at the disputed transition. Avoid sleep-based
proofs: a timing-sensitive test that passes once does not disprove a race. Run TSan separately from ASan and
record which synchronization libraries/instrumented code it can observe. Helgrind/DRD and TSan have different
models and instrumentation constraints; agreement improves evidence but does not prove thread safety.

Distinguish these outcomes:

- Data race: conflicting unsynchronized accesses violating language requirements.
- Logical race: a legal interleaving breaks a higher-level contract, even if individual accesses are atomic.
- Deadlock: a reachable cycle of dependencies prevents progress.
- Starvation: some participant cannot make progress under relevant scheduling assumptions.
- Contention or false sharing: a measured performance cost, requiring a representative workload.

Quick: trace one shared object's access discipline. Standard: include shutdown/cancellation and lock order.
Deep: follow cross-module callbacks, publication, lifetime and deterministic interleavings, then challenge each
candidate with actual synchronization and reachability. Exhaustive: broaden schedules, worker counts, failure
injection and bounded models as technically applicable. Never label a clean sanitizer run proof of correctness.
