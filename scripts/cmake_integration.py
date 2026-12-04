"""Exercise the complete CMake CLI in a real delegated, quota-bound service."""

import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path


def delegation():
    rel = Path("/proc/self/cgroup").read_text().strip().split("::")[-1]
    parent = Path("/sys/fs/cgroup") / rel.lstrip("/")
    supervisor = parent / "supervisor"
    supervisor.mkdir(exist_ok=True)
    (supervisor / "cgroup.procs").write_text(str(os.getpid()))
    (parent / "cgroup.subtree_control").write_text("+cpu +memory +pids")
    return parent


def run_case(target, output, config, parent, instrumented=True, env=None):
    executable = Path(sys.executable).with_name("sourcewitness")
    argv = [
        str(executable),
        "audit",
        str(target),
        "--output",
        str(output),
        "--config",
        str(config),
        "--workflow",
        "cmake",
        "--trust-target",
        "--cgroup-parent",
        str(parent),
    ]
    if instrumented:
        argv.append("--sanitizers")
    completed = subprocess.run(
        argv, capture_output=True, text=True, timeout=400, env=env, check=False
    )
    assert completed.returncode == 3, completed.stderr
    return json.loads((output / "audit.json").read_text(encoding="utf-8"))


def failure_cases(work, config, parent):
    outcomes = {}
    for name, content in {
        "configure": 'cmake_minimum_required(VERSION 3.21)\nproject(expected_failure LANGUAGES NONE)\nmessage(FATAL_ERROR "expected fixture outcome")\n',
        "no-tests": "cmake_minimum_required(VERSION 3.21)\nproject(no_tests LANGUAGES NONE)\nenable_testing()\n",
        "script": 'cmake_minimum_required(VERSION 3.21)\nproject(script_case LANGUAGES NONE)\nenable_testing()\nadd_test(NAME script COMMAND "${CMAKE_CURRENT_SOURCE_DIR}/check.sh")\n',
        "build": "cmake_minimum_required(VERSION 3.21)\nproject(build_case LANGUAGES CXX)\nadd_executable(broken main.cpp)\n",
    }.items():
        source = work / ("target-" + name)
        source.mkdir()
        (source / "CMakeLists.txt").write_text(content)
        if name == "script":
            script = source / "check.sh"
            script.write_text("#!/bin/sh\nexit 0\n")
            script.chmod(0o755)
        if name == "build":
            (source / "main.cpp").write_text("invalid translation unit;\n")
        report = run_case(source, work / ("result-" + name), config, parent, False)
        outcomes[name] = report["pipeline"]["status"]
        assert report["target_unchanged"], name
        if name == "configure":
            assert outcomes[name] == "baseline-configure-failed"
        elif name == "build":
            assert outcomes[name] == "baseline-build-or-test-blocked"
        elif name == "no-tests":
            assert outcomes[name] == "partial"
            assert report["test_suites"]["baseline"]["no_tests"]
        else:
            assert report["test_suites"]["baseline"]["counts"]["passed"] == 1
    env = dict(os.environ, PATH="/nonexistent")
    missing = run_case(
        work / "target-script", work / "missing-tools", config, parent, False, env
    )
    assert missing["pipeline"]["status"] == "blocked"
    assert any("missing required tool" in item for item in missing["limitations"])
    outcomes["missing-tools"] = "blocked"
    return outcomes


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
        build_map = bad["build_maps"]["baseline"]
        targets = {
            target["name"]: target
            for target in build_map["configurations"][0]["targets"]
        }
        assert build_map["status"] == "complete"
        assert targets["frame_stream"]["type"] == "STATIC_LIBRARY"
        assert (
            targets["frame_stream"]["id"]
            in targets["frame_stream_tests"]["build_dependencies"]
        )
        assert {source["path"] for source in targets["frame_stream"]["sources"]} == {
            "src/decoder.cpp",
            "src/statistics.cpp",
        }
        assert good["build_maps"]["baseline"]["status"] == "complete"
        assert bad["build_maps"]["sanitizers"]["status"] == "complete"
        outcomes = failure_cases(work, config, parent)
        # Export redacted evidence, retaining detailed local artifacts only on request.
        summary = {
            "status": "passed",
            "invocation": "installed console entrypoint",
            "failure_cases": outcomes,
            "fixture": "original frame-stream development fixture",
            "baseline": bad["test_suites"]["baseline"]["counts"],
            "instrumented": bad["test_suites"]["sanitizers"]["counts"],
            "reproduced_findings": len(verified),
            "repeated_failures": bad["test_suites"]["repeated-failures"]["counts"],
            "source_unchanged": bad["target_unchanged"],
            "correct_control_findings": len(good["findings"]),
            "build_map": {
                "status": build_map["status"],
                "codemodel_version": build_map["provenance"]["version"],
                "targets_checked": ["frame_stream", "frame_stream_tests"],
                "test_depends_on_library": True,
                "library_sources": [
                    source["path"] for source in targets["frame_stream"]["sources"]
                ],
                "instrumented_map": bad["build_maps"]["sanitizers"]["status"],
                "correct_control_map": good["build_maps"]["baseline"]["status"],
            },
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
