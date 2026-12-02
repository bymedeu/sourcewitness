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

GPT (including the requested 6.1 Sol), Claude and GLM are priority test families. All currently **not tested**
with this toolkit. Mistral, Gemini, DeepSeek, Qwen, Kimi and local/open-weight models likewise have no executed
model evaluation. No extra API key is required for manual skills in an existing host. GLM support is an architectural
target; no endpoint/tool-calling/streamed-usage compatibility has been demonstrated. Future probes must record
exact model ID, host version, context limits, tool execution, structured output and usage-reporting support.

## Tools and platforms

Linux/Python 3.14.7: unit and packaging checks executed locally. Python 3.11-3.13, Windows and macOS: pending CI.
Clang 23.1.1: analyzer output, ASan and libFuzzer crash reproduction executed under real cgroups.
clang-tidy and Cppcheck: command builders and parser tests only; full integration untested.
CMake/CTest: sample project supplied; build execution is recorded separately when performed.
Mull, FuzzTest, Google Benchmark, coverage, CodeQL, Semgrep, Valgrind, perf, CBMC and KLEE: no working
integrated adapter claim. Installed executable detection must not be interpreted as support.
