"""Rate inventory coverage against a compile database; pure data, no execution."""

import os
import re
from pathlib import Path

from .headers import approximate

ROLES = frozenset({"translation-unit", "header", "other"})
_WINDOWS_ABSOLUTE = re.compile(r"^[A-Za-z]:[\\/]")


def _realpath(path: str) -> str:
    return os.path.realpath(path)


def _absolute(path: str) -> bool:
    return os.path.isabs(path) or bool(_WINDOWS_ABSOLUTE.match(path))


def _validated_inventory(inventory):
    if (
        not isinstance(inventory, dict)
        or not isinstance(inventory.get("files"), list)
        or not isinstance(inventory.get("excluded_directories"), list)
        or isinstance(inventory.get("translation_units"), bool)
        or not isinstance(inventory.get("translation_units"), int)
    ):
        raise ValueError(
            "expected an inventory from discovery.discover with files, a"
            " translation_units count and excluded_directories"
        )
    files, folded = {}, {}
    for item in inventory["files"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or not item["path"]
            or item.get("role") not in ROLES
        ):
            raise ValueError(
                "inventory files must be records with a nonempty path and a role"
                " of translation-unit, header or other"
            )
        if item["path"] in files:
            raise ValueError("inventory file paths must be unique")
        files[item["path"]] = item
        folded.setdefault(os.path.normcase(item["path"]), item["path"])
    excluded = []
    for item in inventory["excluded_directories"]:
        if (
            not isinstance(item, dict)
            or not isinstance(item.get("path"), str)
            or not item["path"]
        ):
            raise ValueError(
                "inventory excluded_directories must be records with a nonempty path"
            )
        excluded.append(item["path"])
    return files, folded, excluded


def _validated_database(database):
    if (
        not isinstance(database, dict)
        or not isinstance(database.get("entries"), dict)
        or not isinstance(database.get("duplicates"), list)
    ):
        raise ValueError("expected a compile database from compdb.load")
    for key, entry in database["entries"].items():
        if (
            not isinstance(key, str)
            or not key
            or not isinstance(entry, dict)
            or not isinstance(entry.get("directory"), str)
            or not entry["directory"]
            or not isinstance(entry.get("file"), str)
            or not entry["file"]
        ):
            raise ValueError(
                "compile database entries must record a directory and a file"
            )
    return database


def _relative_if_under(path: str, root: str) -> str | None:
    """Return the root-relative posix path when path lies under root, else None."""
    norm_path, norm_root = os.path.normcase(path), os.path.normcase(root)
    prefix = norm_root if norm_root.endswith(os.sep) else norm_root + os.sep
    if norm_path == norm_root:
        return ""
    if norm_path.startswith(prefix):
        return path[len(prefix) :].replace(os.sep, "/").replace("\\", "/")
    return None


def _absolute_posix(path: str) -> str:
    return path.replace(os.sep, "/").replace("\\", "/")


def _top_level(path: str) -> str:
    """First path component, or the empty string for root-level files."""
    return path.split("/", 1)[0] if "/" in path else ""


def _under_exclusion(path: str, roots) -> bool:
    return any(path == root or path.startswith(root + "/") for root in roots)


def _canonical(entry: dict, root: str) -> tuple[str, str]:
    """Resolve one database entry to ('under', rel) or ('external', absolute)."""
    file, directory = entry["file"], entry["directory"]
    candidate = file if _absolute(file) else os.path.join(directory, file)
    resolved = _realpath(candidate)
    rel = _relative_if_under(resolved, root)
    if rel is None:
        rel = _relative_if_under(candidate, root)
    if rel is not None:
        return "under", rel
    return "external", _absolute_posix(resolved)


def rate(inventory: dict, database: dict, root: Path) -> dict:
    """Compare scanned inventory against a compile database; never executes anything."""
    files, folded, excluded = _validated_inventory(inventory)
    _validated_database(database)
    root = Path(root).resolve(strict=True)
    root_string = _realpath(str(root))
    under, external, aliases = {}, {}, 0
    for entry in database["entries"].values():
        place, value = _canonical(entry, root_string)
        bucket = under if place == "under" else external
        if value in bucket:
            aliases += 1
        else:
            bucket[value] = True
    matched, missing = [], []
    for rel in under:
        if rel in files:
            matched.append(rel)
        elif os.path.normcase(rel) in folded:
            matched.append(folded[os.path.normcase(rel)])
        else:
            missing.append(rel)
    missing_from_scan, missing_in_excluded = [], []
    for rel in sorted(missing):
        if _under_exclusion(rel, excluded):
            missing_in_excluded.append(rel)
        else:
            missing_from_scan.append(rel)
    conflicts = database.get("conflicts")
    if not isinstance(conflicts, int) or isinstance(conflicts, bool):
        conflicts = 0
    translation_units = [
        path for path, item in files.items() if item["role"] == "translation-unit"
    ]
    compiled = {rel for rel in matched}
    denominator = len(matched) + len(missing_from_scan)
    fraction = len(matched) / denominator if denominator else 0.0
    uncompiled = sorted(path for path in translation_units if path not in compiled)
    uncompiled_directories = {}
    for path in uncompiled:
        key = _top_level(path)
        uncompiled_directories[key] = uncompiled_directories.get(key, 0) + 1
    limitations = [
        (
            "The file-level rating counts only database-listed files; header"
            " reachability is approximated separately from recorded include paths."
        ),
        (
            "The database reflects only the build configurations recorded when it"
            " was generated; unconfigured or excluded targets remain invisible."
        ),
        "A matched file is inventoried, not semantically reviewed.",
    ]
    if external:
        limitations.append(
            "Entries outside the scan root are reported but excluded from the rating."
        )
    if missing_in_excluded:
        limitations.append(
            "Database files under excluded directories are reported separately;"
            " they fall outside the inventory policy and do not lower the rating."
        )
    if not denominator:
        limitations.append(
            "No compile database files were located under the scan root; coverage is"
            " unrated rather than zero."
        )
    return {
        "compile_database": {
            "entries": len(database["entries"]),
            "unique_files": len(under) + len(external),
            "duplicates": len(database["duplicates"]),
            "alias_spells": aliases,
            "config_conflicts": conflicts,
            "external_files": len(external),
        },
        "matched_files": sorted(matched),
        "missing_from_scan": missing_from_scan,
        "missing_in_excluded_trees": missing_in_excluded,
        "external_files": sorted(external),
        "uncompiled_translation_units": uncompiled,
        "uncompiled_translation_units_by_directory": dict(
            sorted(uncompiled_directories.items())
        ),
        "database_top_level_directories": sorted({_top_level(rel) for rel in under}),
        "coverage": {
            "compiled_files_found": len(matched),
            "compile_database_files": denominator,
            "fraction": fraction,
        },
        "header_coverage": approximate(inventory, database, root),
        "inventory_translation_units": {
            "total": len(translation_units),
            "with_compile_command": sum(path in compiled for path in translation_units),
        },
        "rating": round(100 * fraction) if denominator else None,
        "limitations": limitations,
    }
