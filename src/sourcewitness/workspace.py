"""Bounded audit snapshots and source-integrity checks."""

import hashlib
import os
import shutil
import stat
from pathlib import Path

EXCLUDED = {".git", ".venv", "__pycache__", "build", "node_modules"}


def digest(path: Path) -> str:
    value = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            value.update(chunk)
    return value.hexdigest()


def _traversal_failure(error):
    raise error


def snapshot(source: Path, destination: Path, byte_limit: int, file_limit=10000):
    source = source.resolve(strict=True)
    if destination.exists() or destination.resolve().is_relative_to(source):
        raise ValueError("snapshot must be a new directory outside the target")
    manifest, size = [], 0
    destination.mkdir(parents=True)
    for base, directories, files in os.walk(
        source, followlinks=False, onerror=_traversal_failure
    ):
        directories[:] = sorted(d for d in directories if d not in EXCLUDED)
        for name in directories:
            if Path(base, name).is_symlink():
                raise ValueError(
                    "directory symlinks require an explicit snapshot policy"
                )
        for name in sorted(files):
            path = Path(base, name)
            resolved = path.resolve(strict=True)
            if not resolved.is_relative_to(source) or not resolved.is_file():
                raise ValueError("snapshot refuses external symlinks and special files")
            size += resolved.stat().st_size
            if size > byte_limit or len(manifest) >= file_limit:
                raise ValueError("snapshot exceeds configured storage/file budget")
            relative = path.relative_to(source)
            copied = destination / relative
            copied.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(resolved, copied)
            original_hash = digest(resolved)
            mode = stat.S_IMODE(resolved.stat().st_mode)
            if original_hash != digest(copied) or mode != stat.S_IMODE(
                copied.stat().st_mode
            ):
                raise ValueError("source changed while snapshotting")
            manifest.append(
                {"path": relative.as_posix(), "sha256": original_hash, "mode": mode}
            )
    return {
        "files": manifest,
        "bytes": size,
        "excluded_directory_names": sorted(EXCLUDED),
    }


def unchanged(source: Path, manifest: dict) -> bool:
    try:
        return all(
            digest(source / item["path"]) == item["sha256"]
            and (
                "mode" not in item
                or stat.S_IMODE((source / item["path"]).stat().st_mode) == item["mode"]
            )
            for item in manifest["files"]
        )
    except OSError:
        return False


def disk_usage(root: Path):
    return sum(
        path.stat().st_size
        for path in root.rglob("*")
        if path.is_file() and not path.is_symlink()
    )
