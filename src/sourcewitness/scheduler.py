"""Deterministic DAG admission for simulated or host-supplied workers.

This coordinates decisions; OS enforcement remains the execution layer's job.
"""

from dataclasses import dataclass


@dataclass
class Task:
    id: str
    dependencies: tuple[str, ...] = ()
    kind: str = "reasoning"
    memory_bytes: int = 0
    state: str = "queued"


class Scheduler:
    def __init__(self, tasks, max_workers=6, memory_bytes=1024**3):
        if max_workers < 1 or memory_bytes < 1:
            raise ValueError("positive budgets required")
        self.tasks = {task.id: task for task in tasks}
        if len(self.tasks) != len(tasks):
            raise ValueError("duplicate task ID")
        self.max_workers = max_workers
        self.memory_bytes = memory_bytes
        self.pressure = False
        for task in tasks:
            if (
                task.kind
                not in {"reasoning", "compile", "test", "fuzz", "mutation", "benchmark"}
                or task.memory_bytes < 0
            ):
                raise ValueError("invalid task demand")
            if set(task.dependencies) - self.tasks.keys():
                raise ValueError("missing dependency")
        visited, active = set(), set()

        def visit(key):
            if key in active:
                raise ValueError("task graph cycle")
            if key in visited:
                return
            active.add(key)
            for dependency in self.tasks[key].dependencies:
                visit(dependency)
            active.remove(key)
            visited.add(key)

        for key in self.tasks:
            visit(key)

    def admit(self):
        running = [t for t in self.tasks.values() if t.state == "running"]
        if self.pressure or len(running) >= self.max_workers:
            return None
        for task in self.tasks.values():
            if task.state != "queued" or any(
                self.tasks[d].state != "done" for d in task.dependencies
            ):
                continue
            if (
                task.memory_bytes + sum(t.memory_bytes for t in running)
                > self.memory_bytes
            ):
                continue
            if task.kind != "reasoning" and any(t.kind != "reasoning" for t in running):
                continue
            if task.kind == "benchmark" and running:
                continue
            if any(t.kind == "benchmark" for t in running):
                continue
            task.state = "running"
            return task.id
        return None

    def complete(self, key, success=True):
        if self.tasks[key].state != "running":
            raise ValueError("task is not running")
        self.tasks[key].state = "done" if success else "blocked"

    def telemetry(self):
        return {
            "pressure": self.pressure,
            "tasks": [
                {
                    "id": t.id,
                    "state": t.state,
                    "kind": t.kind,
                    "memory_bytes": t.memory_bytes,
                }
                for t in self.tasks.values()
            ],
        }
