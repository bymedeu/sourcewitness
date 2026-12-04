"""Real cooperating-client stress; run in a capped, delegated Linux service only."""

import json
import os
import subprocess
import sys
import time
from pathlib import Path

from sourcewitness.execution import Boundary, EnforcementUnavailable, run_trusted


def counters(path):
    return {
        key: int(value)
        for key, value in (line.split() for line in path.read_text().splitlines())
    }


def client(parent):
    # Each session starts one command with competing descendants. All are ordinary
    # deterministic Python processes; no model/agent work is delegated.
    worker = "import time,pathlib; end=time.monotonic()+2; exec('while time.monotonic()<end: pass'); print(pathlib.Path('/proc/self/cgroup').read_text().strip())"
    program = (
        "import subprocess,sys,time,json,pathlib; "
        "start=time.monotonic(); "
        "group=pathlib.Path('/proc/self/cgroup').read_text().strip(); "
        f"children=[subprocess.Popen([sys.executable,'-c',{worker!r}],stdout=subprocess.PIPE,text=True) for _ in range(2)]; "
        "child_groups=[p.communicate()[0].strip() for p in children]; "
        "assert all(p.returncode==0 for p in children); "
        "print(json.dumps({'start':start,'end':time.monotonic(),'group':group,'child_groups':child_groups}))"
    )
    result = run_trusted([sys.executable, "-c", program], Boundary(parent), timeout=15)
    assert result["status"] == "completed", result
    result["observed"] = json.loads(result.pop("output"))
    print(json.dumps(result))


def main(destination):
    rel = Path("/proc/self/cgroup").read_text().strip().split("::")[-1]
    parent = Path("/sys/fs/cgroup") / rel.lstrip("/")
    assert parent.name.endswith(".service"), "dedicated systemd service required"
    # Verify an outer finite ceiling before starting any busy descendants.
    quota, period = (parent / "cpu.max").read_text().split()
    assert quota != "max" and int(quota) / int(period) <= 0.7
    memory = (parent / "memory.max").read_text().strip()
    assert memory != "max" and int(memory) <= 256 * 1024**2
    supervisor = parent / "supervisor"
    supervisor.mkdir(exist_ok=True)
    (supervisor / "cgroup.procs").write_text(str(os.getpid()))
    (parent / "cgroup.subtree_control").write_text("+cpu +memory +pids")
    boundary = Boundary(parent)
    enforcement = boundary.establish()
    start = time.monotonic()
    before = counters(boundary.path / "cpu.stat")
    sessions = [
        subprocess.Popen(
            [sys.executable, __file__, "--client", str(parent)],
            stdout=subprocess.PIPE,
            stderr=subprocess.PIPE,
            text=True,
        )
        for _ in range(2)
    ]
    results = []
    try:
        for session in sessions:
            output, error = session.communicate(timeout=25)
            assert session.returncode == 0, error
            results.append(json.loads(output))
    finally:
        for session in sessions:
            if session.poll() is None:
                session.kill()
            session.wait()
    elapsed = time.monotonic() - start
    after = counters(boundary.path / "cpu.stat")
    intervals = sorted(
        [result["observed"] for result in results], key=lambda item: item["start"]
    )
    assert intervals[0]["end"] <= intervals[1]["start"], (
        "execution lease allowed overlap"
    )
    assert all(item["group"].endswith("/sourcewitness") for item in intervals)
    assert all(
        group == item["group"] for item in intervals for group in item["child_groups"]
    )
    used = (after["usage_usec"] - before["usage_usec"]) / 1e6
    quota, period = map(int, enforcement["quota"].split())
    allowance = quota / period * elapsed + 0.3
    assert used <= allowance, (used, allowance)
    second_parent = parent / "other-delegation"
    second_parent.mkdir()
    try:
        try:
            Boundary(second_parent).register_shared_parent()
        except EnforcementUnavailable:
            competing_parent_rejected = True
        else:
            raise AssertionError("second live delegation was accepted")
    finally:
        second_parent.rmdir()
    # A parent that ignores a memory-killed descendant must still be classified
    # as a resource failure from real kernel counters.
    allocating_child = "data=bytearray(512*1024**2)"
    ignoring_parent = f"import subprocess,sys; subprocess.run([sys.executable,'-c',{allocating_child!r}],check=False)"
    oom = run_trusted([sys.executable, "-c", ignoring_parent], boundary, timeout=15)
    assert oom["returncode"] == 0, oom
    assert (
        oom["status"] == "failed" and oom["termination_reason"] == "cgroup-oom-kill"
    ), oom
    assert oom["resource_events"]["memory"]["oom_kill"] >= 1, oom
    timeout = run_trusted(
        [sys.executable, "-c", "import time; time.sleep(20)"], boundary, timeout=0.5
    )
    assert timeout["status"] == "timeout", timeout
    assert "populated 0" in (boundary.path / "cgroup.events").read_text()
    summary = {
        "status": "passed",
        "enforcement": enforcement,
        "simultaneous_clients": 2,
        "nested_cpu_workers_per_client": 2,
        "serialized_job_intervals": True,
        "nested_cgroup_inheritance": True,
        "aggregate_cpu": {
            "cpu_seconds": used,
            "wall_seconds": elapsed,
            "allowed_cpu_seconds_with_tolerance": allowance,
            "throttled_periods": after.get("nr_throttled", 0)
            - before.get("nr_throttled", 0),
        },
        "conflicting_parent_rejected": competing_parent_rejected,
        "memory_limit_result": {
            key: oom[key]
            for key in ("status", "returncode", "termination_reason", "resource_events")
        },
        "timeout": timeout["status"],
        "descendants_remaining": False,
        "scope": "cooperating installed Python clients on Linux cgroups v2; not external-agent or hostile-code containment",
    }
    print(json.dumps(summary, indent=2))
    if destination:
        Path(destination).write_text(json.dumps(summary, indent=2) + "\n")


if __name__ == "__main__":
    if sys.argv[1:2] == ["--client"]:
        client(Path(sys.argv[2]))
    else:
        main(sys.argv[1] if len(sys.argv) > 1 else None)
