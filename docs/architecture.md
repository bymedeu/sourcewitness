# Architecture and decisions

Portable skills live once under `src/sourcewitness/data/skills` and ship inside the wheel. The installer copies
those authoritative resources to an explicitly chosen new destination. Domain background loads progressively.
The CLI has no provider dependencies and does not issue inference requests.

`discovery` inventories bounded files without executing Git or target build scripts; build trees are excluded
by marker files and every exclusion is reported. `scan` assembles scan reports from that inventory plus a
compile-database rating. `compdb` strictly loads and merges compile databases and never executes recorded
commands. `rating` canonicalizes recorded paths (symlinks, case, Windows 8.3 short names) and compares them
with the inventory; coverage numbers never assert semantic review. `config` validates TOML.
`audit` builds ordered investigation tasks and persists partial state. `findings` validates classification and
root-cause fingerprints. `reporting` separates verified records from candidates and emits SARIF.
`planning` records proposed execution stages and prerequisites without running them. `cmake_audit` coordinates
trusted copied-source build/test/analysis stages and checkpoints actual outcomes. `workspace` tracks the included
file set, content, modes and link destinations with explicit exclusions. `build_map` reads index-referenced
CMake File API replies with bounded expansion; it records build relationships rather than semantic call graphs.
`adapters` constructs argv and parses text diagnostics. `execution` requires delegated Linux cgroups and explicit
trust, serializes cooperating clients and records kernel memory-limit evidence. `scheduler` models dependency
admission and shared expensive-job limits; it is not a native agent dispatcher.

Decisions: use the standard library for runtime portability; TOML avoids a mandatory parser dependency;
semantic reasoning remains in the host; tool diagnostics remain unverified candidates; no root-required installation;
no automatic global package changes; no model-specific core. Rejected: fixed all-tools workflows, guessed confidence
percentages, unbounded subprocesses, one CPU allocation per worker, and presenting cgroups as security isolation.

The current state format is version 1.0 and experimental. JSON Schemas describe configuration, findings, scans and build maps;
Python performs additional cross-field checks. A complete report/state schema and migrations remain unfinished.
