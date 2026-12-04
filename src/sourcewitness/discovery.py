"""Bounded source-only inventory; no target commands or instructions executed."""

import hashlib
import os
from pathlib import Path

EXCLUDE = {
    ".git",
    ".hg",
    ".svn",
    ".venv",
    "venv",
    "node_modules",
    "vendor",
    "third_party",
    "__pycache__",
    ".mypy_cache",
    ".pytest_cache",
    ".ruff_cache",
    ".tox",
    ".cache",
    ".conan",
    ".conan2",
    ".eggs",
}
TU_SUFFIXES = {".c", ".cc", ".cpp", ".cxx"}
HEADER_SUFFIXES = {".h", ".hh", ".hpp", ".hxx", ".ipp", ".tpp", ".inl"}
CPP = TU_SUFFIXES | HEADER_SUFFIXES
BUILD_MARKERS = ("CMakeCache.txt", "build.ninja", ".ninja_deps", ".ninja_log")


def build_tree_marker(directory: Path) -> str | None:
    """Return the first build-tree marker directly inside directory, if any."""
    for marker in BUILD_MARKERS:
        if (directory / marker).is_file():
            return marker
    if (directory / "meson-private").is_dir():
        return "meson-private"
    return None


def discover(root: Path, limit: int = 10000) -> dict:
    root = root.resolve(strict=True)
    if not root.is_dir():
        raise ValueError("scan target must be a directory")
    files, skipped, excluded, databases = [], [], [], []
    errors = []

    def record_error(error, operation="traverse", path=None):
        affected = Path(path or error.filename or root)
        try:
            relative = affected.relative_to(root).as_posix()
        except ValueError:
            relative = "."
        errors.append(
            {
                "path": relative,
                "operation": operation,
                "errno": error.errno,
                "message": error.strerror or str(error),
            }
        )

    digest = hashlib.sha256()
    truncated = False
    for base, directories, names in os.walk(
        root, followlinks=False, onerror=record_error
    ):
        kept = []
        for name in sorted(directories):
            path = Path(base, name)
            if name in EXCLUDE:
                excluded.append(
                    {
                        "path": path.relative_to(root).as_posix(),
                        "reason": "name",
                        "marker": None,
                    }
                )
                continue
            if path.is_symlink():
                excluded.append(
                    {
                        "path": path.relative_to(root).as_posix(),
                        "reason": "symlink",
                        "marker": None,
                    }
                )
                continue
            marker = build_tree_marker(path)
            if marker is None:
                kept.append(name)
                continue
            excluded.append(
                {
                    "path": path.relative_to(root).as_posix(),
                    "reason": "build-tree",
                    "marker": marker,
                }
            )
        directories[:] = kept
        for name in sorted(names):
            path = Path(base, name)
            rel = path.relative_to(root).as_posix()
            if path.is_symlink() or not path.is_file():
                skipped.append(rel)
                continue
            if len(files) >= limit:
                truncated = True
                break
            if name == "compile_commands.json":
                databases.append(rel)
            try:
                size = path.stat().st_size
                content = path.read_bytes() if size <= 2 * 1024**2 else None
            except OSError as exc:
                record_error(exc, "read", path)
                continue
            if size > 2 * 1024**2:
                skipped.append(rel)
                continue
            suffix = path.suffix.lower()
            if suffix in TU_SUFFIXES:
                role = "translation-unit"
            elif suffix in HEADER_SUFFIXES:
                role = "header"
            else:
                role = "other"
            digest.update(rel.encode() + b"\0" + hashlib.sha256(content).digest())
            files.append(
                {
                    "path": rel,
                    "size": size,
                    "cpp": path.suffix in CPP,
                    "language": suffix[1:],
                    "role": role,
                }
            )
        if truncated:
            break
    paths = {f["path"] for f in files}
    build = [
        b
        for b, marker in [
            ("cmake", "CMakeLists.txt"),
            ("make", "Makefile"),
            ("meson", "meson.build"),
            ("bazel", "MODULE.bazel"),
        ]
        if marker in paths
    ]
    head = root / ".git" / "HEAD"
    revision = None
    # Read Git metadata rather than executing Git with repository configuration.
    if head.is_file() and not head.is_symlink():
        value = head.read_text().strip()
        if not value.startswith("ref:"):
            revision = value
        else:
            ref = value[5:]
            candidate = root / ".git" / ref
            if (
                ref.startswith("refs/")
                and ".." not in Path(ref).parts
                and candidate.is_file()
                and not candidate.is_symlink()
            ):
                revision = candidate.read_text().strip()
    languages = {}
    for file in files:
        languages[file["language"]] = languages.get(file["language"], 0) + 1
    return {
        "files": files,
        "build_systems": build,
        "snapshot": digest.hexdigest(),
        "revision": revision,
        "truncated": truncated,
        "skipped": skipped,
        "errors": errors,
        "cpp_files": sum(f["cpp"] for f in files),
        "translation_units": sum(f["role"] == "translation-unit" for f in files),
        "headers": sum(f["role"] == "header" for f in files),
        "languages": dict(
            sorted(languages.items(), key=lambda item: (-item[1], item[0]))
        ),
        "compile_databases": databases,
        "excluded_directories": excluded,
    }
