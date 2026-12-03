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

Scanner v1: executed against a real large C++ checkout of github.com/esa/stng on Windows Python 3.14:
3,641 inventoried files, two merged compile databases (677 entries), Windows 8.3 short-path
canonicalization exercised against long-path scans, warm scans 1.65-1.68 s (cold-cache runs up to
72.9 s on this host). After v1.1 rating semantics, the real target rates 100/100: the three Qt-generated
files inside an excluded build tree are reported in missing_in_excluded_trees instead of counting
against the rating, nine uncompiled translation units group as benchmarks 8 and tests 1, and header
reachability approximation covers 268 of 271 headers (the unreachable three are the unconfigured
benchmark support headers). The full unit suite including the scanner tests and scan-report schema
validation passed on Linux, Windows and macOS CI (Python 3.11 and 3.14), and a CI scan job configures
examples/compile-db-sample with a real CMake on Linux and macOS and asserts the produced report.
A scan of the esa/stng target itself was still executed on Windows only, since that checkout exists
there. Details and acceptance: docs/scanner-v1.md.
