# Tracked implementation roadmap

The full toolkit remains incomplete. Every workstream below has a GitHub issue with acceptance criteria,
prerequisites and a requirement to log the concrete change before implementation. Large workstreams need
bounded child issues. Completion requires actual verification and publication, not merely a commit.

| Issue | Workstream | Prerequisites |
| --- | --- | --- |
| [#9](https://github.com/bymedeu/sourcewitness/issues/9) | Deliver the tracked CMake investigation workflow | none |
| [#10](https://github.com/bymedeu/sourcewitness/issues/10) | Preserve source snapshot metadata and surface copy failures | #9 |
| [#11](https://github.com/bymedeu/sourcewitness/issues/11) | Use one compilation-database loader for scanner and CMake workflows | #9 |
| [#12](https://github.com/bymedeu/sourcewitness/issues/12) | Make CMake stage and investigation coverage outcomes precise | #9 |
| [#13](https://github.com/bymedeu/sourcewitness/issues/13) | Verify the combined CMake workflow after scanner integration | #10, #11, #12 |
| [#14](https://github.com/bymedeu/sourcewitness/issues/14) | Build repository symbol and dependency maps | none |
| [#15](https://github.com/bymedeu/sourcewitness/issues/15) | Expand build and compilation-context compatibility | #11 |
| [#16](https://github.com/bymedeu/sourcewitness/issues/16) | Validate native host discovery and model capabilities | none |
| [#17](https://github.com/bymedeu/sourcewitness/issues/17) | Implement repository-specific Deep investigation planning | #14 |
| [#18](https://github.com/bymedeu/sourcewitness/issues/18) | Complete tested core static-analysis adapters | #11 |
| [#19](https://github.com/bymedeu/sourcewitness/issues/19) | Add reproducible dynamic-analysis and coverage campaigns | #13 |
| [#20](https://github.com/bymedeu/sourcewitness/issues/20) | Implement bounded fuzzing and property/differential workflows | #19 |
| [#21](https://github.com/bymedeu/sourcewitness/issues/21) | Integrate compatible mutation testing | #13 |
| [#22](https://github.com/bymedeu/sourcewitness/issues/22) | Implement numerical and specification evidence workflows | #17 |
| [#23](https://github.com/bymedeu/sourcewitness/issues/23) | Complete finding verification and regression investigation lifecycle | #17 |
| [#24](https://github.com/bymedeu/sourcewitness/issues/24) | Implement representative performance investigation and benchmark integrity | #13 |
| [#25](https://github.com/bymedeu/sourcewitness/issues/25) | Harden aggregate resource supervision and platform support | none |
| [#26](https://github.com/bymedeu/sourcewitness/issues/26) | Provide supported isolated execution environments | #25 |
| [#27](https://github.com/bymedeu/sourcewitness/issues/27) | Add resumability, complete report schemas and authorized publication | #23 |
| [#28](https://github.com/bymedeu/sourcewitness/issues/28) | Build held-out C++ evaluation and budget-matched experiments | #16, #17 |
| [#29](https://github.com/bymedeu/sourcewitness/issues/29) | Evaluate and strengthen all portable specialist skills | #17, #28 |
| [#30](https://github.com/bymedeu/sourcewitness/issues/30) | Close remaining initial-release acceptance gaps | #13, #16, #27, #28 |
| [#31](https://github.com/bymedeu/sourcewitness/issues/31) | Keep planning free of target execution (child of #17) | none |
| [#32](https://github.com/bymedeu/sourcewitness/issues/32) | Activate bounded CI template (child of #30) | workflow publishing scope and delegated runner |
| [#34](https://github.com/bymedeu/sourcewitness/issues/34) | Extract configuration-specific CMake target maps (child of #14) | #13 |
| [#36](https://github.com/bymedeu/sourcewitness/issues/36) | Verify competing sessions and report memory-limit outcomes (child of #25) | #13 |
| [#38](https://github.com/bymedeu/sourcewitness/issues/38) | Detect snapshot file-set and link-target changes (child of #30) | #10 |

Current implementation evidence and residual limits are recorded in implementation-log.md. The original
35-item acceptance ledger remains authoritative for release completion; closing a workstream does not
turn a partial audit or untested compatibility claim into a complete result.

Completed and verified in this pass: #9–#13, #31, #34, #36 and #38. The last three are bounded child changes;
their parent epics remain open. Workstreams #14–#30 and blocked CI activation #32 are still unfinished.
