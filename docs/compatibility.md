# Compatibility evidence

## Hosts

| Host | Current status |
|---|---|
| Generic manual SKILL.md loading | Files packaged and read locally; semantic host behavior not evaluated |
| Codex, Claude Code, Mistral Vibe | Priority integrations; native discovery/end-to-end not tested |
| Gemini CLI, OpenCode, Cursor, Copilot, Cline, Roo Code | Generic manual instructions only; not tested |
| Aider, Continue, Kilo Code, Qwen Code, custom hosts | Generic manual instructions only; not tested |

Vibe official configuration documents custom providers and skill_paths. This is documentation evidence, not
an executed integration. Host-specific installers and capability probes remain unfinished.

## Models

GPT (including 6.1 Sol), Claude and GLM are priority test families. All currently **not tested**
with this toolkit. Mistral, Gemini, DeepSeek, Qwen, Kimi and local/open-weight models likewise have no executed
model evaluation. No extra API key is required for manual skills in an existing host. GLM support is an architectural
target; no endpoint/tool-calling/streamed-usage compatibility has been demonstrated. Future probes must record
exact model ID, host version, context limits, tool execution, structured output and usage-reporting support.

## Tools and platforms

Portable unit, metadata, schema, lint, CLI and packaging checks passed on Linux, Windows and macOS with Python 3.11 and 3.14. Python 3.12-3.13 are not separately tested. This does not establish OS resource enforcement outside the recorded Linux experiment.
Clang 23.1.1: analyzer output, ASan and libFuzzer crash reproduction executed under real cgroups.
clang-tidy and Cppcheck: command builders and parser tests only; full integration untested.
CMake/CTest: sample project supplied; build execution is recorded separately when performed.
Mull, FuzzTest, Google Benchmark, coverage, CodeQL, Semgrep, Valgrind, perf, CBMC and KLEE: no working
integrated adapter claim. Installed executable detection must not be interpreted as support.

Source-only scanner: a historical ten-job CI run validated portable tests on Linux, Windows and macOS and
configured the original compile-db-sample fixture on Linux/macOS. External large-project measurements were
reported by earlier sessions and have not been independently rerun in the correction pass. Current native
Windows parsing requires the corresponding Windows CI test. See docs/scanner-v1.md and docs/review-fixes.md.

## Development update: CMake workflow

CMake/CTest 4.4.4 and Clang 23.1.1 were exercised through the complete CLI workflow on the original multi-file
frame-stream fixture and the correct sample. The workflow preserves target compile definitions, include paths
and C++20 requirements. Native host and model compatibility remain untested. Source-copy isolation does not
establish hostile-code sandbox support. See cmake-workflow.md and cmake-integration-results.json.

CMake File API codemodel 2.11 maps were genuinely collected from CMake 4.4.4 on Linux through the installed
CLI for both configurations of the original multi-file fixture and the correct control. Native Windows/macOS
parsing is not established by this Linux run; multi-configuration, generated-source and abstract-target scenarios
have unit evidence only. See build-maps.md for the precise scope and remaining symbol-analysis limitations.

## Latest portable evidence

At code revision 281b966076b911ba7cdea3a4bc0869f8deace26f, all six Python/OS unit jobs and four POSIX
CMake scan jobs passed. This includes native-platform build-map parser fixture tests; it does not mean the
trusted CMake campaign ran on Windows/macOS. See ci-results.json for the actual run. Installation-results.json
records a separate clean offline Linux wheel installation and CLI smoke checks. No native host/model run follows
from these deterministic checks. The recorded schema and resource experiments have their own distinct scope.
