"""Strict, dependency-free TOML configuration."""

import math
import tomllib
from dataclasses import asdict, dataclass, fields
from pathlib import Path

OBJECTIVES = frozenset(
    [
        "all",
        "quality",
        "bugs",
        "correctness",
        "security",
        "reliability",
        "architecture",
        "cleanliness",
        "maintainability",
        "modern-cpp",
        "conventions",
        "algorithms",
        "numerical",
        "performance",
        "memory",
        "testing",
        "fuzzing",
        "mutation",
        "specification",
        "portability",
        "build",
        "dependencies",
        "documentation",
        "regression",
    ]
)


@dataclass(frozen=True)
class Config:
    depth: str = "deep"
    execution: str = "source-only"
    modification_policy: str = "audit-only"
    objectives: tuple[str, ...] = ("all",)
    cpu_max_percent: float = 80
    cpu_target_percent: float = 70
    memory_soft_percent: float = 70
    memory_max_percent: float = 80
    max_workers: int = 6
    compile_jobs: int = 1
    wall_seconds: int = 3600
    tool_seconds: int = 120
    disk_bytes: int = 2 * 1024**3
    enforcement: str = "strict"

    def __post_init__(self):
        enums = {
            "depth": {"quick", "standard", "deep", "exhaustive"},
            "execution": {"source-only", "tool-assisted", "experimental"},
            "modification_policy": {"audit-only", "audit-and-fix"},
            "enforcement": {"strict", "best-effort"},
        }
        for key, allowed in enums.items():
            if getattr(self, key) not in allowed:
                raise ValueError(f"invalid {key}: {getattr(self, key)!r}")
        if (
            not isinstance(self.objectives, (tuple, list))
            or not self.objectives
            or any(x not in OBJECTIVES for x in self.objectives)
        ):
            raise ValueError("objectives must be a nonempty array of known objectives")
        for key in (
            "cpu_max_percent",
            "cpu_target_percent",
            "memory_soft_percent",
            "memory_max_percent",
        ):
            value = getattr(self, key)
            if (
                isinstance(value, bool)
                or not isinstance(value, (int, float))
                or not math.isfinite(value)
                or not 0 < value <= 80
            ):
                raise ValueError(f"{key} must be finite and in (0, 80]")
        if (
            self.cpu_target_percent > self.cpu_max_percent
            or self.memory_soft_percent > self.memory_max_percent
        ):
            raise ValueError("soft/target limit exceeds hard limit")
        for key in (
            "max_workers",
            "compile_jobs",
            "wall_seconds",
            "tool_seconds",
            "disk_bytes",
        ):
            if type(getattr(self, key)) is not int or getattr(self, key) < 1:
                raise ValueError(f"{key} must be a positive integer")

    def to_dict(self):
        return asdict(self)


def load(path: Path | None) -> Config:
    if path is None:
        return Config()
    data = tomllib.loads(path.read_text())
    unknown = set(data) - {f.name for f in fields(Config)}
    if unknown:
        raise ValueError(f"unknown configuration fields: {sorted(unknown)}")
    return Config(**data)
