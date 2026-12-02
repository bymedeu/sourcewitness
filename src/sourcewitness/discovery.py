"""Bounded source-only inventory; no target commands or instructions executed."""

import hashlib
import os
from pathlib import Path

EXCLUDE = {
    ".git",
    ".venv",
    "node_modules",
    "vendor",
    "third_party",
    "build",
    "__pycache__",
}
CPP = {".c", ".cc", ".cpp", ".cxx", ".h", ".hpp", ".hxx"}


def discover(root: Path, limit: int = 10000) -> dict:
    root = root.resolve(strict=True)
    files, skipped, digest = [], [], hashlib.sha256()
    truncated = False
    for base, directories, names in os.walk(root, followlinks=False):
        directories[:] = sorted(
            d
            for d in directories
            if d not in EXCLUDE and not Path(base, d).is_symlink()
        )
        for name in sorted(names):
            path = Path(base, name)
            rel = path.relative_to(root).as_posix()
            if path.is_symlink() or not path.is_file():
                skipped.append(rel)
                continue
            if len(files) >= limit:
                truncated = True
                break
            size = path.stat().st_size
            if size > 2 * 1024**2:
                skipped.append(rel)
                continue
            content = path.read_bytes()
            digest.update(rel.encode() + b"\0" + hashlib.sha256(content).digest())
            files.append({"path": rel, "size": size, "cpp": path.suffix in CPP})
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
    return {
        "files": files,
        "build_systems": build,
        "snapshot": digest.hexdigest(),
        "revision": revision,
        "truncated": truncated,
        "skipped": skipped,
        "cpp_files": sum(f["cpp"] for f in files),
    }
