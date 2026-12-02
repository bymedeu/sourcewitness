"""Render evidence with explicit coverage and uncertainty."""

import json
from urllib.parse import quote

from .findings import VERIFIED


def markdown(report: dict) -> str:
    lines = [
        "# SourceWitness audit",
        "",
        f"Status: **{report['status']}**. Depth: **{report['config']['depth']}**.",
        f"Revision: `{report['target'].get('revision') or 'unresolved'}`",
        f"Snapshot: `{report['target']['snapshot']}`",
        "",
        "## Resource enforcement",
        "",
        json.dumps(report["resources"]),
        "",
        "## Investigation coverage",
        "",
    ]
    lines += [f"- {t['id']}: {t['state']} — {t['note']}" for t in report["tasks"]]
    for title, selected in [
        ("Verified findings", lambda f: f["verification_status"] in VERIFIED),
        (
            "Candidates and other observations",
            lambda f: f["verification_status"] not in VERIFIED,
        ),
    ]:
        lines += ["", f"## {title}", ""]
        findings = [f for f in report["findings"] if selected(f)]
        if not findings:
            lines += ["None recorded."]
        for finding in findings:
            lines += [
                f"### {finding['id']}: {finding['title']}",
                "",
                f"{finding['severity']} · {finding['verification_status']}",
                "",
                finding["description"],
                "",
                "Evidence:",
                "",
                *[f"- {e}" for e in finding.get("evidence", [])],
            ]
    lines += [
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in report["limitations"]],
        "",
    ]
    return "\n".join(lines)


def sarif(report: dict) -> dict:
    results = []
    for f in report["findings"]:
        if f["verification_status"] in {"false-positive", "duplicate"}:
            continue
        item = {
            "ruleId": f["category"],
            "level": "warning" if f["verification_status"] in VERIFIED else "note",
            "message": {"text": f["description"]},
            "partialFingerprints": {"sourcewitness/v1": f["fingerprint"]},
            "properties": {
                "verificationStatus": f["verification_status"],
                "severity": f["severity"],
            },
        }
        if f.get("path"):
            location = {"artifactLocation": {"uri": quote(f["path"], safe="/")}}
            if type(f.get("line")) is int and f["line"] > 0:
                location["region"] = {"startLine": f["line"]}
            item["locations"] = [{"physicalLocation": location}]
        results.append(item)
    return {
        "$schema": "https://json.schemastore.org/sarif-2.1.0.json",
        "version": "2.1.0",
        "runs": [
            {
                "tool": {"driver": {"name": "SourceWitness", "version": "0.1.0.dev0"}},
                "results": results,
            }
        ],
    }


def issue_preview(report: dict, repository: str) -> list[dict]:
    import re

    if not re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+", repository):
        raise ValueError("repository must be owner/name")
    return [
        {
            "repository": repository,
            "title": f["title"],
            "body": f"{f['description']}\n\nVerification: {f['verification_status']}\n\nEvidence:\n"
            + "\n".join(f"- {e}" for e in f.get("evidence", []))
            + f"\n\n<!-- sourcewitness:{f['fingerprint']} -->",
            "publication": "dry-run; review evidence for confidential content before publishing",
        }
        for f in report["findings"]
        if f["verification_status"] in VERIFIED
        and f["severity"] in {"critical", "high", "medium"}
    ]
