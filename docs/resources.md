# Resource controls

CPU quotas bound aggregate CPU time over scheduling periods, not instantaneous per-core utilization.
The experimental Linux runner requires a delegated cgroups v2 hierarchy with cpu, memory and pids controllers
already enabled. It creates a shared `sourcewitness` child, reads back limits, disables CPU burst, limits memory,
disables swapping, bounds process count, serializes expensive jobs with a kernel lock, and cleans descendant
processes through cgroup.kill. It checks populated state after termination before returning.

All sessions must use the SAME parent. A per-user registry rejects a second live delegation. Concurrent-session and hostile bypass testing remain
incomplete, so full simultaneous-session enforcement acceptance remains open. Existing external agents,
remote inference providers and unrelated applications are outside this runner's control. Discovery reports
its enforcement state separately from a successful explicit execution boundary.

A real development test used this command on a Linux system with a user systemd bus:

```sh
systemd-run --user --wait --pipe --collect --unit=sourcewitness-verification   --property=Delegate=yes --property=CPUQuota=70% --property=MemoryMax=1G   --property=TasksMax=128 --working-directory="$PWD"   /usr/bin/env PYTHONPATH=src /usr/bin/python3 scripts/real_integration.py docs/real-integration-results.json
```

Here CPUQuota=70% means 0.7 logical CPU, not 70% of the machine. The inner runner applied 80% of that parent
capacity: 0.56 CPU. See the JSON for actual samples and throttling. Real tests found memory-page rounding and
asynchronous-cleanup defects; both were corrected.

Windows Job Objects, macOS strict execution, automatic pressure hysteresis, disk-wide quotas and a complete
shared-session supervisor are unimplemented. Scheduler memory admission is simulated; do not confuse it with
measured OOM tests. Configuration fields for unfinished policies are reserved and currently do not enforce them.
No best-effort escape hatch bypasses strict execution checks in this preview.
