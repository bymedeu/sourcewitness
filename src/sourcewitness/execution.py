"""Linux delegated cgroup execution for explicitly trusted local commands.

This boundary is resource control, not a sandbox. The same delegated root must
be used by all sessions. It cannot constrain an existing external agent.
"""

import json
import os
import signal
import subprocess
import sys
import tempfile
import time
from contextlib import contextmanager
from pathlib import Path

from .resources import capacity


class EnforcementUnavailable(RuntimeError):
    pass


def memory_events(path):
    """Read kernel counters; unavailable/malformed accounting fails explicitly."""
    try:
        counters = {
            key: int(value)
            for key, value in (
                line.split()
                for line in (path / "memory.events").read_text().splitlines()
            )
        }
        if not {"oom", "oom_kill"}.issubset(counters) or any(
            value < 0 for value in counters.values()
        ):
            raise ValueError("missing or negative memory counters")
        return counters
    except (OSError, ValueError) as exc:
        raise EnforcementUnavailable(
            f"memory event accounting unavailable: {exc}"
        ) from exc


def classify_exit(returncode, timed_out, events):
    if timed_out:
        return "timeout", "timeout"
    if events.get("oom_kill", 0):
        return "failed", "cgroup-oom-kill"
    if returncode == 0:
        return "completed", "exited"
    return "failed", "signal" if returncode < 0 else "nonzero-exit"


class Boundary:
    def __init__(self, parent: Path, cpu_percent=80, memory_percent=80):
        if not 0 < cpu_percent <= 80 or not 0 < memory_percent <= 80:
            raise ValueError("resource ceiling must be in (0, 80]")
        if sys.platform != "linux":
            raise EnforcementUnavailable("delegated cgroups require Linux")
        self.parent = parent.resolve(strict=True)
        if not self.parent.is_relative_to(Path("/sys/fs/cgroup")):
            raise EnforcementUnavailable(
                "delegation must be on the kernel cgroup hierarchy"
            )
        if not (self.parent / "cgroup.controllers").is_file():
            raise EnforcementUnavailable("not a cgroups v2 delegation")
        self.path = self.parent / "sourcewitness"
        self.cpu_percent = cpu_percent
        self.memory_percent = memory_percent

    @contextmanager
    def lease(self, timeout=30):
        import fcntl

        # A local kernel lock coordinates sessions without creating lock files.
        descriptor = os.open(self.parent, os.O_RDONLY | os.O_DIRECTORY)
        try:
            deadline = time.monotonic() + timeout
            while True:
                try:
                    fcntl.flock(descriptor, fcntl.LOCK_EX | fcntl.LOCK_NB)
                    break
                except BlockingIOError:
                    if time.monotonic() >= deadline:
                        raise EnforcementUnavailable("shared job lease timed out")
                    time.sleep(0.02)
            yield
        finally:
            os.close(descriptor)

    def establish(self):
        self.register_shared_parent()
        with self.lease():
            return self._establish_locked()

    def _establish_locked(self):
        info = capacity()
        if info["detection_errors"] or info["effective_memory_bytes"] is None:
            raise EnforcementUnavailable("cannot establish effective capacity")
        # Include quotas on the selected delegation, even if not an ancestor
        # of the calling agent. Otherwise sibling delegation can overestimate.
        cpus = info["effective_cpus"]
        memory = info["effective_memory_bytes"]
        current = self.parent
        while True:
            for name in ("cpu.max", "memory.max"):
                file = current / name
                if file.exists():
                    value = file.read_text().split()
                    if value[0] != "max":
                        if name == "cpu.max":
                            cpus = min(cpus, int(value[0]) / int(value[1]))
                        else:
                            memory = min(memory, int(value[0]))
            if current == current.parent:
                break
            current = current.parent
        quota = max(1, int(cpus * self.cpu_percent / 100 * 100000))
        page_size = os.sysconf("SC_PAGE_SIZE")
        memory_limit = int(memory * self.memory_percent / 100) // page_size * page_size
        settings = {
            "cpu.max": f"{quota} 100000",
            "memory.max": str(memory_limit),
            "memory.swap.max": "0",
            "pids.max": "256",
        }
        try:
            self.path.mkdir(exist_ok=True)
            populated = "populated 1" in (self.path / "cgroup.events").read_text()
            if populated:
                if any(
                    (self.path / key).read_text().strip() != value
                    for key, value in settings.items()
                ):
                    raise EnforcementUnavailable(
                        "active sessions have incompatible resource limits"
                    )
            else:
                for key, value in settings.items():
                    (self.path / key).write_text(value)
            burst = self.path / "cpu.max.burst"
            if burst.exists():
                burst.write_text("0")
            if any(
                (self.path / key).read_text().strip() != value
                for key, value in settings.items()
            ):
                raise EnforcementUnavailable("resource limit readback failed")
        except OSError as exc:
            raise EnforcementUnavailable(
                f"cgroup delegation unavailable: {exc}"
            ) from exc
        return {
            "backend": "cgroup-v2",
            "quota": settings["cpu.max"],
            "memory_max": settings["memory.max"],
            "hard_limit_verified": True,
            "coverage": "commands launched through this shared delegation only",
        }

    def register_shared_parent(self):
        """Prevent cooperating sessions from silently choosing separate quotas."""
        import fcntl

        runtime = Path("/run/user") / str(os.getuid()) / "sourcewitness"
        try:
            runtime.mkdir(mode=0o700, exist_ok=True)
            if (
                runtime.is_symlink()
                or runtime.stat().st_uid != os.getuid()
                or runtime.stat().st_mode & 0o077
            ):
                raise EnforcementUnavailable("unsafe supervisor registry permissions")
            descriptor = os.open(runtime, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
            try:
                fcntl.flock(descriptor, fcntl.LOCK_EX)
                registry = runtime / "boundary.json"
                if registry.is_symlink():
                    raise EnforcementUnavailable("unsafe supervisor registry file")
                if registry.exists():
                    data = json.loads(registry.read_text())
                    registered = Path(data["parent"])
                    if registered.exists() and registered != self.parent:
                        raise EnforcementUnavailable(
                            "another shared delegation is already registered; use the existing parent"
                        )
                registry.write_text(json.dumps({"parent": str(self.parent)}))
            finally:
                os.close(descriptor)
        except (OSError, ValueError, KeyError) as exc:
            raise EnforcementUnavailable(
                f"shared parent registry unavailable: {exc}"
            ) from exc


def run_trusted(
    argv: list[str],
    boundary: Boundary,
    timeout=120,
    output_limit=1024**2,
    cwd: Path | None = None,
    env_overrides: dict | None = None,
    file_limit=128 * 1024**2,
) -> dict:
    """Execute trusted argv under the shared cgroup; serialize expensive jobs."""
    if not argv or timeout <= 0 or output_limit < 1:
        raise ValueError("nonempty command and positive bounds required")
    boundary.register_shared_parent()
    requested_at = time.monotonic()
    # Keep one shared expensive job active; future scheduling may broaden this.
    with boundary.lease(timeout=timeout), tempfile.TemporaryFile() as output:
        enforcement = boundary._establish_locked()
        memory_before = memory_events(boundary.path)
        started = time.monotonic()
        remaining = timeout - (started - requested_at)
        if remaining <= 0:
            raise EnforcementUnavailable("command budget exhausted while queued")
        code = "import os,sys,resource; resource.setrlimit(resource.RLIMIT_FSIZE,(int(sys.argv[2]),int(sys.argv[2]))); open(sys.argv[1]+'/cgroup.procs','w').write(str(os.getpid())); os.execvpe(sys.argv[3],sys.argv[3:],os.environ)"
        env = {
            k: os.environ[k]
            for k in ("PATH", "LANG", "LC_ALL", "SYSTEMROOT")
            if k in os.environ
        }
        env.update(
            {
                "CMAKE_BUILD_PARALLEL_LEVEL": "1",
                "CTEST_PARALLEL_LEVEL": "1",
                "OMP_NUM_THREADS": "1",
                "MAKEFLAGS": "-j1",
            }
        )
        if env_overrides:
            if set(env_overrides) - {"ASAN_OPTIONS", "UBSAN_OPTIONS"}:
                raise ValueError("unsupported execution environment override")
            env.update(env_overrides)
        process = subprocess.Popen(
            [sys.executable, "-c", code, str(boundary.path), str(file_limit), *argv],
            stdout=output,
            stderr=subprocess.STDOUT,
            env=env,
            start_new_session=True,
            cwd=cwd,
        )
        status = "completed"
        try:
            process.wait(timeout=remaining)
        except subprocess.TimeoutExpired:
            status = "timeout"
        finally:
            # Clean up descendants even when the immediate parent exits first.
            try:
                os.killpg(process.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
            process.wait()
            # A descendant can create another process group. Kill the shared
            # cgroup too; the lease ensures no other toolkit job is active.
            kill_file = boundary.path / "cgroup.kill"
            if kill_file.exists():
                kill_file.write_text("1")
                cleanup_deadline = time.monotonic() + 2
                while "populated 1" in (boundary.path / "cgroup.events").read_text():
                    if time.monotonic() >= cleanup_deadline:
                        raise EnforcementUnavailable(
                            "descendant cleanup did not complete"
                        )
                    time.sleep(0.01)
        output.seek(0)
        data = output.read(output_limit)
        memory_after = memory_events(boundary.path)
        if any(
            memory_after.get(key, -1) < value for key, value in memory_before.items()
        ):
            raise EnforcementUnavailable("memory event counters changed unexpectedly")
        memory_delta = {
            key: value - memory_before.get(key, 0)
            for key, value in memory_after.items()
        }
        status, termination_reason = classify_exit(
            process.returncode, status == "timeout", memory_delta
        )
        return {
            "argv": argv,
            "returncode": process.returncode,
            "status": status,
            "termination_reason": termination_reason,
            "resource_events": {"memory": memory_delta},
            "wall_seconds": time.monotonic() - started,
            "output": data.decode(errors="replace"),
            "output_truncated": len(data) >= output_limit,
            "enforcement": enforcement,
        }
