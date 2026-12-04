"""Exercise the complete CMake CLI in a real delegated, quota-bound service."""

import contextlib
import io
import json
import os
import sys
import tempfile
from pathlib import Path

from sourcewitness.cli import main


def delegation():
    rel = Path("/proc/self/cgroup").read_text().strip().split("::")[-1]
    parent = Path("/sys/fs/cgroup") / rel.lstrip("/")
    supervisor = parent / "supervisor"
    supervisor.mkdir(exist_ok=True)
    (supervisor / "cgroup.procs").write_text(str(os.getpid()))
    (parent / "cgroup.subtree_control").write_text("+cpu +memory +pids")
    return parent


def run_case(target, output, config, parent):
    with contextlib.redirect_stdout(io.StringIO()):
        code = main(
            [
                "audit",
                str(target),
                "--output",
                str(output),
                "--config",
                str(config),
                "--workflow",
                "cmake",
                "--sanitizers",
                "--trust-target",
                "--cgroup-parent",
                str(parent),
            ]
        )
    assert code == 3, code  # Semantic review is still unfinished.
    return json.loads((output / "audit.json").read_text())


def main_test(destination):
    parent = delegation()
    root = Path(__file__).resolve().parents[1]
    with tempfile.TemporaryDirectory() as temp:
        work = Path(temp)
        config = work / "config.toml"
        config.write_text(
            'depth="deep"\nexecution="tool-assisted"\ntool_seconds=120\nwall_seconds=300\n'
        )
        bad = run_case(root / "examples/frame-stream", work / "bad", config, parent)
        assert bad["target_unchanged"], bad["limitations"]
        assert bad["test_suites"]["baseline"]["counts"] == {
            "passed": 3,
            "failed": 0,
            "skipped": 0,
        }, bad["test_suites"]
        assert bad["test_suites"]["sanitizers"]["counts"]["failed"] == 1, bad[
            "test_suites"
        ]
        verified = [
            f for f in bad["findings"] if f["verification_status"] == "reproduced"
        ]
        assert verified, bad["test_suites"]["sanitizers"]
        assert bad["test_suites"]["repeated-failures"]["counts"]["failed"] == 1
        assert len(verified[0]["verification_history"]) == 2
        assert not any("no tools executed" in item for item in bad["limitations"])
        good = run_case(root / "examples/sample", work / "good", config, parent)
        assert good["target_unchanged"] and not good["findings"], good
        assert good["test_suites"]["sanitizers"]["counts"]["passed"] == 1
        # Export redacted evidence, retaining detailed local artifacts only on request.
        summary = {
            "status": "passed",
            "fixture": "original frame-stream development fixture",
            "baseline": bad["test_suites"]["baseline"]["counts"],
            "instrumented": bad["test_suites"]["sanitizers"]["counts"],
            "reproduced_findings": len(verified),
            "repeated_failures": bad["test_suites"]["repeated-failures"]["counts"],
            "source_unchanged": bad["target_unchanged"],
            "correct_control_findings": len(good["findings"]),
            "enforcement": bad["resources"],
            "stages": bad["pipeline"]["stages"],
            "tool_versions": bad["tool_versions"],
            "semantic_review": "not performed by CLI",
        }
        print(json.dumps(summary, indent=2))
        if destination:
            Path(destination).write_text(json.dumps(summary, indent=2) + "\n")
        if len(sys.argv) > 2:
            import shutil

            shutil.copytree(work / "bad", sys.argv[2])


if __name__ == "__main__":
    main_test(sys.argv[1] if len(sys.argv) > 1 else None)
