"""Read-only Linux resource discovery and fail-closed execution eligibility.

Discovery is not enforcement. This version never claims a detected parent quota
is a toolkit-owned aggregate boundary.
"""

import os
import platform
from pathlib import Path


def capacity(cgroup_root=Path("/sys/fs/cgroup"), proc=Path("/proc")) -> dict:
    affinity = (
        len(os.sched_getaffinity(0))
        if hasattr(os, "sched_getaffinity")
        else (os.cpu_count() or 1)
    )
    effective = float(affinity)
    quotas, errors = [], []
    memory = None
    try:
        for line in (proc / "meminfo").read_text().splitlines():
            if line.startswith("MemTotal:"):
                memory = int(line.split()[1]) * 1024
        rel = next(
            line.split("::", 1)[1]
            for line in (proc / "self/cgroup").read_text().splitlines()
            if "::" in line
        )
        current = cgroup_root / rel.lstrip("/")
        if not current.resolve().is_relative_to(cgroup_root.resolve()):
            raise ValueError("cgroup path escapes root")
        while True:
            quota_file = current / "cpu.max"
            if quota_file.exists():
                quota, period = quota_file.read_text().split()
                if quota != "max":
                    value = int(quota) / int(period)
                    effective = min(effective, value)
                    quotas.append(value)
            mem_file = current / "memory.max"
            if mem_file.exists():
                value = mem_file.read_text().strip()
                if value != "max":
                    memory = (
                        min(memory, int(value)) if memory is not None else int(value)
                    )
            if current == cgroup_root:
                break
            current = current.parent
    except (OSError, ValueError, StopIteration, ZeroDivisionError) as exc:
        errors.append(str(exc))
    return {
        "platform": platform.system(),
        "affinity_cpus": affinity,
        "effective_cpus": effective,
        "ancestor_cpu_quotas": quotas,
        "effective_memory_bytes": memory,
        "detection_errors": errors,
        "enforcement": "unavailable",
        "hard_limit_verified": False,
        "execution_allowed": False,
        "reason": "A shared supervised enforcement backend has not been implemented; source-only operation is available.",
    }
