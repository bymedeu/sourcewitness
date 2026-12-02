# SourceWitness audit

Status: **partial**. Depth: **deep**.
Revision: `unresolved`
Snapshot: `2a34fe2806880b05d883ec59831f8f7b35e2265ac8a5788c87f73857ff69202b`

## Resource enforcement

{"backend": "cgroup-v2", "hard_limit_verified": true, "quota": "56000 100000", "coverage": "original fixture commands in dedicated systemd service; external agent excluded"}

## Investigation coverage

- context: investigated — Inventory only; semantic understanding requires agent review.
- baseline: not-investigated — Requires agent investigation or authorized tools.
- contracts: not-investigated — Requires agent investigation or authorized tools.
- cross-module-review: not-investigated — Requires agent investigation or authorized tools.
- error-paths: not-investigated — Requires agent investigation or authorized tools.
- experiments: not-investigated — Requires agent investigation or authorized tools.
- adversarial-verification: not-investigated — Requires agent investigation or authorized tools.
- variant-analysis: not-investigated — Requires agent investigation or authorized tools.

## Verified findings

### SW-eaf7b56cfe2b: Unconditional null pointer dereference

high · self-verified

The original fixture initializes p to nullptr and then evaluates *p without changing p. The executed Clang analyzer reports core.NullDereference. This is a deliberately seeded development defect, not an external project finding.

Evidence:

- scripts/real_integration.py reconstructs the semantically equivalent compact source and executes Clang 23.1.1 under cgroups.
- docs/real-integration-results.json records the actual warning and command completion.
- Source-level self-verification: p is initialized null and no intervening operation changes it before indirection.

## Candidates and other observations

None recorded.

## Limitations

- Deliberately seeded development fixture; no real-world effectiveness claim.
- Deep task graph remains partial; only the narrow defect was investigated.
- No independent agent verification was performed.
