"""Parse CTest's JUnit artifact; never infer pass from missing tests."""

import re
import xml.etree.ElementTree as ET
from pathlib import Path


def parse_junit(path: Path, source: Path):
    if not path.is_file() or path.stat().st_size > 16 * 1024**2:
        raise ValueError("missing or oversized CTest JUnit artifact")
    data = path.read_bytes()
    if b"<!DOCTYPE" in data.upper() or b"<!ENTITY" in data.upper():
        raise ValueError("XML entities are not accepted")
    try:
        root = ET.fromstring(data)
    except ET.ParseError as exc:
        raise ValueError(f"invalid CTest JUnit: {exc}") from exc
    tests = []
    for case in root.iter("testcase"):
        status = "passed"
        if case.find("failure") is not None or case.find("error") is not None:
            status = "failed"
        if case.find("skipped") is not None:
            status = "skipped"
        output = "\n".join(
            node.text or ""
            for node in case
            if node.tag in {"system-out", "system-err", "failure", "error"}
        )
        tests.append(
            {
                "name": case.get("name", "unnamed"),
                "status": status,
                "seconds": case.get("time"),
                "output": output,
            }
        )
    return {
        "tests": tests,
        "counts": {
            state: sum(t["status"] == state for t in tests)
            for state in ["passed", "failed", "skipped"]
        },
        "no_tests": not tests,
    }


def sanitizer_findings(results: dict, source: Path):
    findings = []
    for test in results["tests"]:
        output = test["output"]
        match = re.search(
            r"(?:ERROR: AddressSanitizer:|runtime error:)\s*([^\n]+)", output
        )
        if not match:
            continue
        # A trace must identify target source; dependency-only errors remain test failures.
        location = re.search(
            re.escape(str(source)) + r"[/\\]([^\s:]+):(\d+)(?::\d+)?", output
        )
        if not location:
            continue
        findings.append(
            {
                "title": match[1],
                "category": "runtime-safety",
                "root_cause": f"{location[1]}:{location[2]}:{match[1].split(' on address')[0]}",
                "description": f"Instrumented CTest case {test['name']} produced a sanitizer diagnostic. Impact and production reachability require review.",
                "path": location[1].replace("\\", "/"),
                "line": int(location[2]),
                "severity": "medium",
                "confidence": "strong",
                "verification_status": "reproduced",
                "evidence": [output],
                "detection_method": "instrumented-existing-test",
                "verification_history": [
                    {"method": "runtime-instrumentation", "independent_agent": False}
                ],
            }
        )
    return findings
