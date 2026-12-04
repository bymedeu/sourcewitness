"""Deterministic source scans: bounded inventory plus compile-database rating."""

import hashlib
import json
import time
from pathlib import Path

from . import __version__
from .compdb import load, merge
from .discovery import discover
from .rating import rate


def _recorded_path(path: Path, root: Path) -> str:
    path = Path(path).resolve(strict=True)
    if path.is_relative_to(root):
        return path.relative_to(root).as_posix()
    return path.as_posix()


def _merged_database(root: Path, requested: list, inventory: dict) -> tuple:
    if requested:
        paths = [Path(path).resolve(strict=True) for path in requested]
    else:
        paths = [root / rel for rel in inventory["compile_databases"]]
    return merge([load(path) for path in paths]), paths


def create(root: Path, databases=None, limit: int = 10000) -> dict:
    """Scan a source tree read-only; rating never executes recorded commands."""
    if isinstance(limit, bool) or not isinstance(limit, int) or limit <= 0:
        raise ValueError("scan limit must be a positive integer")
    started = time.monotonic()
    root = Path(root).resolve(strict=True)
    inventory = discover(root, limit=limit)
    limitations = [
        "Deterministic inventory does not perform semantic source review.",
        (
            "Build trees are excluded by markers and symlinked directories are"
            " not traversed; every exclusion is reported and excluded files are"
            " not inventoried."
        ),
        "Files larger than 2 MiB are skipped, not hashed.",
        "No target code executed.",
    ]
    requested = list(databases) if databases else []
    detected = inventory["compile_databases"]
    database, used = None, []
    context_fingerprint = None
    if requested or detected:
        merged, used = _merged_database(root, requested, inventory)
        database = rate(inventory, merged, root)
        context = {
            key: {field: entry[field] for field in ("directory", "file", "arguments")}
            for key, entry in merged["entries"].items()
        }
        context_fingerprint = hashlib.sha256(
            json.dumps(context, sort_keys=True).encode("utf-8")
        ).hexdigest()
    else:
        limitations.append(
            "No compile database was found or provided; coverage is unrated."
        )
    if inventory["truncated"]:
        limitations.append("Inventory limit reached; the scan is partial.")
    if inventory.get("errors"):
        limitations.append(
            "Inventory read/traversal failures occurred; the scan is partial. See repository.errors."
        )
    return {
        "schema_version": "1.0",
        "toolkit_version": __version__,
        "status": "partial"
        if inventory["truncated"] or inventory.get("errors")
        else "complete",
        "target": {
            "revision": inventory["revision"],
            "snapshot": inventory["snapshot"],
        },
        "repository": inventory,
        "compile_databases": {
            "detected": detected,
            "context_fingerprint": context_fingerprint,
            "rated": [_recorded_path(path, root) for path in used],
        },
        "rating": database,
        "wall_seconds": time.monotonic() - started,
        "limitations": limitations,
    }


def save(report: dict, directory: Path):
    directory.mkdir(parents=True, exist_ok=True)
    path = directory / "scan.json"
    temporary = directory / ".scan.tmp"
    temporary.write_text(json.dumps(report, indent=2) + "\n", encoding="utf-8")
    temporary.replace(path)
