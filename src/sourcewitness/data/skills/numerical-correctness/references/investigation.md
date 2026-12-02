# numerical-correctness: investigation options

Options: stability; units; tolerances; special values.

## Quick

Select one high-risk operation or contract. Inspect its implementation and immediate caller.
Record a concrete question and either one supported candidate or why the evidence is insufficient.

## Standard

Follow the selected operation through callers and dependencies. Include normal, boundary and failure behavior.
Use an existing relevant test or inexpensive tool where authorized; distinguish covered from unexamined paths.

## Deep (default)

Separate conditioning of the problem from stability of the algorithm; track units and error propagation; test cancellation and scale extremes.

Trace the contract across module boundaries, including constructors/setup, state mutation and cleanup.
Compare the contract with existing tests and specifications. Perform this targeted experiment where applicable:

**Use a higher-precision or independently derived oracle with absolute and relative tolerances.**

Challenge reachability and the oracle; investigate contrary evidence. Search related implementations for the same
root cause after confirmation. Record inspected paths, unsupported assumptions and residual uncertainty.

## Exhaustive

Extend Deep with additional state combinations, input sizes or toolchains selected from the domain options.
Use a second verification pass and an independent oracle or bounded model where applicable.
Checkpoint before budget exhaustion; report exactly which additional paths remain unexplored.
Exhaustive never implies mathematical completeness.

## Domain-specific traps

Relative error is ill-conditioned near zero. Do not promote an observation into a verified defect until its contract and impact are established.

## Evidence deliverable

Record revision, configuration, input, expected relation, observation, tool version when used,
termination reason, reproduction command and evidence limitations. If no execution was authorized,
provide complete source-level reasoning or retain the item as a candidate.

## Establish a numerical contract

Record physical units, coordinate frame, epoch/time scale if applicable, valid domain and required accuracy.
Separate a mathematical identity from its finite-precision implementation. Do not choose a tolerance until the
expected scale and error sources are known. Compare magnitudes using an absolute bound near zero and a relative
bound away from zero; neither tolerance should hide a discontinuity or unit mismatch.

For each operation identify the following failure mechanisms:

| Mechanism | Investigation | Useful counterexample shape |
|---|---|---|
| Cancellation | Subtraction of close large values | Almost equal operands with a small meaningful difference |
| Intermediate overflow | Result may be representable although an intermediate is not | Large components followed by normalization |
| Accumulated error | Long summations with changing magnitude/sign | Small terms added after a large partial sum |
| Conditioning | Small input changes genuinely produce large output changes | Inputs close to a singular or degenerate case |
| Conversion | Integer exactness lost before the main calculation | Values adjacent to the floating-point exact-integer boundary |
| NaN handling | Comparisons can all be false | Invalid intermediate reaching a sorting or termination predicate |
| Angular wrapping | Equivalent angles may straddle a boundary | Values immediately around a full revolution or branch cut |

Follow conversions across module boundaries. A locally correct formula can receive degrees where radians are
expected or a timestamp in a different time scale. For angles, distinguish distance on a periodic domain from
ordinary subtraction. For coordinates, check frame and handedness before comparing components.

## Select an independent oracle

Prefer analytic small cases, higher-precision evaluation with a documented error bound, independently derived
identities, or a separately implemented trusted library. Agreement between two copies of the same formula is
weak evidence. Investigate disagreements rather than declaring the higher-precision result automatically correct:
it may use different units, branch conventions or constants.

Quick: inspect one formula and its units. Standard: cover representative, degenerate and non-finite inputs.
Deep: trace units and precision through callers, derive scale-sensitive counterexamples, quantify error and
verify the oracle. Exhaustive: expand precision modes, input conditioning, compiler transformations and platforms
where justified. Fast-math changes must be treated as semantic choices, not ordinary optimization toggles.
