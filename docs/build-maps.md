# CMake target and source maps

The trusted CMake audit requests codemodel v2 through the official File API before configuration.
Each successful configure records its own map at build_maps.baseline or build_maps.sanitizers in audit.json.
This describes the generated build system for that configuration. Missing/invalid replies and unresolved
dependencies produce explicit blocked stages; other feasible build/test work continues.

The map preserves configuration names, target IDs/names/types, abstract/imported flags, source membership,
CMake's generated markers, reported build dependencies and unresolved dependency IDs. Source paths are relative
to the source or build root where applicable; external paths remain explicit. Provenance identifies the exact
index and target metadata files. Maps conform to schemas/build-map-v1.schema.json.

For replies from an existing build, without running any target commands:

```sh
sourcewitness build-map /path/to/existing/build > /tmp/target-map.json
```

The build must have been configured with an empty query file at
.cmake/api/v1/query/client-sourcewitness/codemodel-v2 (or the shared query/codemodel-v2 location).
The CMake audit creates its owned query automatically in its copied workspace. An existing build without
a query/reply is reported as unavailable; the read-only command does not configure it. Exit 0 means the
metadata map has no unresolved target IDs, 3 means unresolved IDs remain, and 2 means invalid/unavailable input.
None of these exits certifies a build or a semantic investigation.

Use the maps to trace which targets own a source, locate tests that depend on a library, and select adjacent
components to investigate. Check the recorded configuration before generalizing to another build. Dependencies
can include transitive edges and describe build ordering; they do not establish direct linking, calls, runtime
data flow or architectural correctness. Cycles in static-library link relationships may not appear in this graph.

Imported/interface targets without build rules are absent from older codemodel versions before 2.9. Newer
abstractTargets are retained when present. Vendor ownership, symbol declarations and callers remain unfinished
under #14. Existing replies can be stale; parsing them does not establish a successful current configuration.

The reader is bounded to 8 MiB of unique JSON replies, 10,000 reply objects/target references and 100,000
source/dependency items across configurations. Exceeding these bounds is reported rather than silently dropping
objects. Missing concurrent-regeneration files require a new read after configuration settles. Metadata paths
must be native to the current OS; Windows replies are not reinterpreted as POSIX paths.

Reference: [official CMake File API documentation](https://cmake.org/cmake/help/latest/manual/cmake-file-api.7.html).
The parser is original code; no third-party implementation or documentation text was copied.
