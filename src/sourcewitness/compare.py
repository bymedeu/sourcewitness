"""Diff persisted audits and published issues; pure data, never tools or trackers."""

import re

MARKER = re.compile(r"<!-- sourcewitness:([0-9a-f]{64}) -->")
FINGERPRINT = re.compile(r"[0-9a-f]{64}")


def _state(name, state):
    if (
        not isinstance(state, dict)
        or state.get("schema_version") != "1.0"
        or not isinstance(state.get("findings"), list)
        or not isinstance(state.get("tasks"), list)
        or not isinstance(state.get("target"), dict)
        or "revision" not in state["target"]
        or "snapshot" not in state["target"]
    ):
        raise ValueError(
            f"{name} must be a schema 1.0 audit state with findings, tasks"
            " and a target carrying revision and snapshot"
        )
    findings, tasks = {}, {}
    for finding in state["findings"]:
        fingerprint = finding.get("fingerprint") if isinstance(finding, dict) else None
        if not isinstance(fingerprint, str) or not FINGERPRINT.fullmatch(fingerprint):
            raise ValueError(
                f"{name} findings must be records with a 64-hex-character fingerprint"
            )
        if fingerprint in findings:
            raise ValueError(f"{name} findings must have unique fingerprints")
        findings[fingerprint] = finding
    for task in state["tasks"]:
        if (
            not isinstance(task, dict)
            or not isinstance(task.get("id"), str)
            or not task["id"]
            or not isinstance(task.get("state"), str)
        ):
            raise ValueError(
                f"{name} tasks must be records with a nonempty id and a string state"
            )
        if task["id"] in tasks:
            raise ValueError(f"{name} task ids must be unique")
        tasks[task["id"]] = task
    return findings, tasks


def _entry(finding):
    entry = {
        "fingerprint": finding["fingerprint"],
        "title": finding.get("title"),
        "severity": finding.get("severity"),
        "verification_status": finding.get("verification_status"),
    }
    if "path" in finding:
        entry["path"] = finding["path"]
    return entry


def _change(before, after):
    return None if before == after else {"from": before, "to": after}


def compare(baseline: dict, current: dict) -> dict:
    """Pure diff of two persisted audit states; never re-audits the target."""
    baseline_findings, baseline_tasks = _state("baseline", baseline)
    current_findings, current_tasks = _state("current", current)
    resolved, unchanged = [], []
    for fingerprint, finding in baseline_findings.items():
        if fingerprint not in current_findings:
            resolved.append(_entry(finding))
        else:
            successor = current_findings[fingerprint]
            unchanged.append(
                {
                    "fingerprint": fingerprint,
                    "title": successor.get("title"),
                    "severity_change": _change(
                        finding.get("severity"), successor.get("severity")
                    ),
                    "verification_change": _change(
                        finding.get("verification_status"),
                        successor.get("verification_status"),
                    ),
                }
            )
    new = [
        _entry(finding)
        for fingerprint, finding in current_findings.items()
        if fingerprint not in baseline_findings
    ]
    changed = {}
    for task_id, task in baseline_tasks.items():
        successor = current_tasks.get(task_id)
        if successor is None or successor["state"] != task["state"]:
            changed[task_id] = {
                "baseline_state": task["state"],
                "current_state": None if successor is None else successor["state"],
            }
    for task_id, task in current_tasks.items():
        if task_id not in baseline_tasks:
            changed[task_id] = {"baseline_state": None, "current_state": task["state"]}
    investigated = {
        "baseline": sum(t["state"] == "investigated" for t in baseline_tasks.values()),
        "current": sum(t["state"] == "investigated" for t in current_tasks.values()),
    }
    return {
        "resolved": resolved,
        "new": new,
        "unchanged": unchanged,
        "tasks": {"changed": changed, "investigated": investigated},
        "target": {
            "baseline_revision": baseline["target"]["revision"],
            "current_revision": current["target"]["revision"],
            "baseline_snapshot": baseline["target"]["snapshot"],
            "current_snapshot": current["target"]["snapshot"],
        },
        "summary": {
            "resolved": len(resolved),
            "new": len(new),
            "unchanged": len(unchanged),
        },
        "limitations": [
            "Comparison keys off root-cause fingerprints, which ignore line motion.",
            (
                "A finding absent from the current audit is not proof it was fixed, "
                "only that it was not recorded; audits are partial."
            ),
        ],
    }


def already_published(previews: list[dict], issue_bodies: list[str]) -> dict:
    """Match previews against published issue bodies; never fetches issues itself."""
    if not isinstance(previews, list) or not isinstance(issue_bodies, list):
        raise ValueError("previews and issue bodies must be lists")
    published = {}
    for index, body in enumerate(issue_bodies):
        if not isinstance(body, str):
            raise ValueError("issue bodies must be strings")
        for fingerprint in MARKER.findall(body):
            published.setdefault(fingerprint, index)
    fresh, duplicates = [], []
    for preview in previews:
        if not isinstance(preview, dict) or not isinstance(preview.get("title"), str):
            raise ValueError("previews must be records with a string title")
        body = preview.get("body")
        if not isinstance(body, str):
            raise ValueError("preview body must be a string")
        fingerprints = MARKER.findall(body)
        if len(fingerprints) != 1:
            raise ValueError("preview body must contain exactly one fingerprint marker")
        fingerprint = fingerprints[0]
        if fingerprint in published:
            duplicates.append(
                {
                    "preview_title": preview["title"],
                    "fingerprint": fingerprint,
                    "existing_issue_index": published[fingerprint],
                }
            )
        else:
            fresh.append(preview)
    return {"new": fresh, "duplicates": duplicates}
