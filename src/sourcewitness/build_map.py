"""Configuration-specific maps from index-referenced CMake File API replies."""

import json
import os
import stat
from pathlib import Path, PureWindowsPath


def request_codemodel(build: Path):
    query = build / ".cmake/api/v1/query/client-sourcewitness/codemodel-v2"
    query.parent.mkdir(parents=True, exist_ok=True)
    query.touch()


def _object(value):
    if not isinstance(value, dict):
        raise ValueError("CMake metadata: expected an object")
    return value


def _objects(value):
    if not isinstance(value, list) or not all(isinstance(item, dict) for item in value):
        raise ValueError("CMake metadata: expected an array of objects")
    return value


def _text(value, empty=False):
    if not isinstance(value, str) or "\0" in value or (not value and not empty):
        raise ValueError("CMake metadata: expected a string")
    return value


def _flag(record, key):
    value = record.get(key, False)
    if type(value) is not bool:
        raise ValueError(f"CMake metadata: {key} must be a boolean")
    return value


def _native_path(value):
    path = Path(_text(value))
    if os.name != "nt" and PureWindowsPath(value).is_absolute():
        raise ValueError(
            "CMake map requires native paths; read Windows replies on Windows"
        )
    return path


class ReplyReader:
    def __init__(self, directory, byte_limit, object_limit):
        self.directory = directory.resolve(strict=True)
        self.remaining, self.object_limit = byte_limit, object_limit
        self.cache = {}

    def read(self, filename):
        filename = _text(filename)
        if "/" in filename or "\\" in filename or not filename.endswith(".json"):
            raise ValueError("CMake reply reference must be a JSON filename")
        if filename in self.cache:
            return self.cache[filename]
        if len(self.cache) >= self.object_limit:
            raise ValueError("CMake metadata object budget exhausted")
        path = (self.directory / filename).resolve(strict=True)
        if path.parent != self.directory or not stat.S_ISREG(path.stat().st_mode):
            raise ValueError(
                "CMake reply must be a regular file inside the reply directory"
            )
        with path.open("rb") as stream:
            content = stream.read(self.remaining + 1)
        if len(content) > self.remaining:
            raise ValueError("CMake metadata byte budget exhausted")
        self.remaining -= len(content)
        try:
            record = _object(json.loads(content))
        except (ValueError, UnicodeError, RecursionError) as exc:
            raise ValueError(f"Invalid CMake JSON reply: {filename}") from exc
        self.cache[filename] = record
        return record


def _source(record, source_root, build_root):
    path = _native_path(record.get("path"))
    path = Path(os.path.abspath(path if path.is_absolute() else source_root / path))
    for location, root in (("build", build_root), ("source", source_root)):
        if path.is_relative_to(root):
            return {
                "path": path.relative_to(root).as_posix(),
                "location": location,
                "generated": _flag(record, "isGenerated"),
            }
    return {
        "path": path.as_posix(),
        "location": "external",
        "generated": _flag(record, "isGenerated"),
    }


def _target(reference, reader, source_root, build_root, abstract):
    record = reader.read(reference.get("jsonFile"))
    target_id = _text(record.get("id"))
    name = _text(record.get("name"))
    if reference.get("id") != target_id or reference.get("name") != name:
        raise ValueError("CMake target reference does not match target metadata")
    return {
        "id": target_id,
        "name": name,
        "type": _text(record.get("type")),
        "abstract": abstract or _flag(record, "abstract"),
        "imported": _flag(record, "imported"),
        "generator_provided": _flag(record, "isGeneratorProvided"),
        "metadata_file": reference["jsonFile"],
        "sources": [
            _source(item, source_root, build_root)
            for item in _objects(record.get("sources", []))
        ],
        "build_dependencies": sorted(
            {_text(item.get("id")) for item in _objects(record.get("dependencies", []))}
        ),
    }


def load_map(
    build: Path, byte_limit=8 * 1024**2, object_limit=10000, item_limit=100000
):
    """Read an existing native-platform reply without running CMake or target code."""
    if any(
        type(value) is not int or value < 1
        for value in (byte_limit, object_limit, item_limit)
    ):
        raise ValueError("CMake metadata budgets must be positive integers")
    reply = build / ".cmake/api/v1/reply"
    indices = sorted(reply.glob("index-*.json"))
    if not indices:
        raise ValueError(
            "No CMake File API index; request codemodel-v2 before configuration"
        )
    reader = ReplyReader(reply, byte_limit, object_limit)
    index = reader.read(indices[-1].name)
    owned = _object(_object(index.get("reply")).get("client-sourcewitness", {}))
    reference = _object(owned.get("codemodel-v2", index["reply"].get("codemodel-v2")))
    model = reader.read(reference.get("jsonFile"))
    version = _object(model.get("version"))
    if (
        model.get("kind") != "codemodel"
        or type(version.get("major")) is not int
        or version["major"] != 2
    ):
        raise ValueError("Unsupported CMake codemodel major version")
    if type(version.get("minor")) is not int or version["minor"] < 0:
        raise ValueError("Invalid CMake codemodel minor version")
    paths = _object(model.get("paths"))
    source_root, build_root = (
        _native_path(paths.get(key)) for key in ("source", "build")
    )
    if not source_root.is_absolute() or not build_root.is_absolute():
        raise ValueError("CMake codemodel roots must be absolute native paths")
    source_root, build_root = (
        Path(os.path.abspath(path)) for path in (source_root, build_root)
    )
    configurations = []
    target_count = 0
    remaining_items = item_limit
    names = set()
    for config in _objects(model.get("configurations")):
        name = _text(config.get("name"), empty=True)
        if name in names:
            raise ValueError("Duplicate CMake configuration name")
        names.add(name)
        references = [
            (item, abstract)
            for key, abstract in (("targets", False), ("abstractTargets", True))
            for item in _objects(config.get(key, []))
        ]
        target_count += len(references)
        if target_count > object_limit:
            raise ValueError("CMake target reference budget exhausted")
        reference_ids = [_text(item.get("id")) for item, _ in references]
        if len(set(reference_ids)) != len(reference_ids):
            raise ValueError("Duplicate CMake target ID in configuration")
        targets = []
        for item, abstract in references:
            record = reader.read(item.get("jsonFile"))
            remaining_items -= len(_objects(record.get("sources", []))) + len(
                _objects(record.get("dependencies", []))
            )
            if remaining_items < 0:
                raise ValueError("CMake source/dependency item budget exhausted")
            targets.append(_target(item, reader, source_root, build_root, abstract))
        ids = {item["id"] for item in targets}
        if len(ids) != len(targets):
            raise ValueError("Duplicate CMake target ID in configuration")
        configurations.append(
            {
                "name": name,
                "targets": sorted(targets, key=lambda item: (item["name"], item["id"])),
                "unresolved_dependencies": sorted(
                    {
                        dependency
                        for target in targets
                        for dependency in target["build_dependencies"]
                        if dependency not in ids
                    }
                ),
            }
        )
    if not configurations:
        raise ValueError("CMake codemodel contains no configurations")
    return {
        "schema_version": "1.0",
        "status": "partial"
        if any(config["unresolved_dependencies"] for config in configurations)
        else "complete",
        "provenance": {
            "format": "CMake File API codemodel",
            "version": version,
            "index": indices[-1].name,
            "codemodel": reference["jsonFile"],
            "source_root": str(source_root),
            "build_root": str(build_root),
        },
        "configurations": sorted(configurations, key=lambda item: item["name"]),
        "limitations": [
            "Build dependencies may include transitive edges; they are not direct link or call relationships.",
            "Maps describe configured targets, not source symbols, runtime data flow or semantic architecture.",
            "Imported/interface targets may be omitted by codemodel versions before 2.9.",
            "Generated markers come from CMake; vendor/provenance classification is not inferred.",
            "Existing replies may be stale; parsing them does not establish a successful current build.",
        ],
    }
