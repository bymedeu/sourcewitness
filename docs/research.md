# Research and provenance

Sources consulted during development (documentation research is not integration testing):

- [Agent Skills specification](https://agentskills.io/specification): portable metadata and progressive disclosure.
- [REA](https://github.com/morluto/rea): specialized agent/tool methodology; no copied content.
- [Trail of Bits Skills](https://github.com/trailofbits/skills): audit workflows and specialist skill organization; no copied skills.
- [Anthropic PR Review Toolkit](https://github.com/anthropics/claude-code/tree/main/plugins/pr-review-toolkit): specialized review organization.
- [Linux cgroups v2](https://docs.kernel.org/admin-guide/cgroup-v2.html): hierarchy, cpu.max and inherited membership.
- [Windows Job Objects](https://learn.microsoft.com/en-us/windows/win32/procthread/job-objects): investigated, backend not implemented.
- [Clang analyzer](https://clang.llvm.org/docs/ClangStaticAnalyzer.html) and [ASan](https://clang.llvm.org/docs/AddressSanitizer.html): genuine local experiments.
- [CMake File API](https://cmake.org/cmake/help/latest/manual/cmake-file-api.7.html): original codemodel-v2 map reader; build dependency semantics, generated-source markers and configuration provenance.
- [libFuzzer](https://llvm.org/docs/LibFuzzer.html): original harness compilation and crash reproduction.
- [FuzzTest](https://github.com/google/fuzztest/blob/main/doc/quickstart-cmake.md): investigated; integration unfinished.
- [Mull](https://mull-project.com/getting-started/installation/): compiler-plugin LLVM matching; no compatible installation exercised.
- [Google Benchmark](https://google.github.io/benchmark/user_guide.html): measurement methodology; no library integration exercised.
- [Vibe configuration](https://docs.mistral.ai/vibe/code/cli/configuration): provider and skill-path mechanisms; not host-tested.
- [ReviewBench](https://github.com/review-bench/ReviewBench): relevant PR evaluation methodology; no model experiment executed.

Research still required before full release: other host-native discovery formats, GLM endpoint capabilities,
C++ Core Guidelines/Google/CERT profile mappings, remaining compiler/tool versions and licenses, formal verification
applicability, current orchestration research and a broader testing-research review. These are unfinished tasks,
not implied coverage from a bibliography. No trademark clearance or comprehensive package-name clearance is claimed.
