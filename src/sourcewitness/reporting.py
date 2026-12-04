"""Render evidence with explicit coverage and uncertainty."""

import json
from urllib.parse import quote

from . import __version__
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
    if "execution_plan" in report:
        plan = report["execution_plan"]
        lines += [
            "",
            "## Proposed execution (not started)",
            "",
            f"Workflow: {plan['workflow']}; tools: {', '.join(plan['tools']) or 'none'}; instrumented: {plan['sanitizers']}",
            "",
            *[f"- {step['id']}: {step['state']}" for step in plan["steps"]],
            "",
            "Prerequisites:",
            "",
            *[f"- {item}" for item in plan["prerequisites"]],
            "",
            "Known blockers:",
            "",
            *(
                [f"- {item}" for item in plan["blockers"]]
                or [
                    "None identified by read-only planning; execution prerequisites remain unverified."
                ]
            ),
        ]
    if "pipeline" in report:
        lines += [
            "",
            "## Deterministic workflow",
            "",
            f"Status: {report['pipeline']['status']}",
            "",
        ]
        lines += [
            f"- {stage['name']}: {stage['status']}"
            + (f" — {stage['reason']}" if stage.get("reason") else "")
            for stage in report["pipeline"]["stages"]
        ]
    for build, build_map in report.get("build_maps", {}).items():
        lines += [
            "",
            f"## Build map: {build}",
            "",
            f"Metadata status: {build_map['status']}. Build dependencies can include transitive edges.",
            "",
        ]
        for config in build_map["configurations"]:
            lines += [
                f"Configuration: {config['name'] or '(unspecified)'}; {len(config['targets'])} targets.",
                "",
            ]
            names = {target["id"]: target["name"] for target in config["targets"]}
            for target in config["targets"][:20]:
                dependencies = (
                    ", ".join(
                        names.get(item, item) for item in target["build_dependencies"]
                    )
                    or "none reported"
                )
                lines.append(
                    f"- {target['name']} ({target['type']}): {len(target['sources'])} sources; build dependencies: {dependencies}"
                )
            if len(config["targets"]) > 20:
                lines.append("- Additional targets retained in audit.json.")
            lines += [
                "",
                f"Unresolved dependencies: {', '.join(config['unresolved_dependencies']) or 'none'}",
                "",
            ]
        lines += [f"- {item}" for item in build_map["limitations"]]
    for name, suite in report.get("test_suites", {}).items():
        lines += [
            "",
            f"## Test suite: {name}",
            "",
            f"Counts: {json.dumps(suite['counts'])}; no tests: {suite['no_tests']}",
            "",
        ]
        lines += [f"- {test['name']}: {test['status']}" for test in suite["tests"]]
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
                "tool": {"driver": {"name": "SourceWitness", "version": __version__}},
                "results": results,
            }
        ],
    }


def scan_markdown(report: dict) -> str:
    repository = report["repository"]
    lines = [
        "# SourceWitness scan",
        "",
        f"Status: **{report['status']}**",
        f"Revision: `{report['target'].get('revision') or 'unresolved'}`",
        f"Snapshot: `{report['target']['snapshot']}`",
        "",
        "## Inventory",
        "",
        f"- Files: {len(repository['files'])} (skipped: {len(repository['skipped'])})",
        (
            f"- C++ translation units: {repository['translation_units']}"
            f" (headers: {repository['headers']})"
        ),
        "- Languages: "
        + ", ".join(
            f"{name} {count}"
            for name, count in list(repository["languages"].items())[:8]
        ),
        "",
        "## Excluded directories",
        "",
    ]
    if repository["excluded_directories"]:
        lines += [
            f"- {entry['path']} ({entry['reason']}"
            + (f": {entry['marker']}" if entry["marker"] else "")
            + ")"
            for entry in repository["excluded_directories"]
        ]
    else:
        lines += ["None."]
    databases = report["compile_databases"]
    lines += [
        "",
        "## Compile databases",
        "",
        f"- Detected: {', '.join(databases['detected']) or 'none'}",
        f"- Rated: {', '.join(databases['rated']) or 'none'}",
        "",
        "## Coverage rating",
        "",
    ]
    rating = report["rating"]
    if rating is None or rating["rating"] is None:
        lines += ["Unrated: no compile-database files were rated (see limitations)."]
    else:
        coverage = rating["coverage"]
        units = rating["inventory_translation_units"]
        lines += [
            (
                f"- Rating: {rating['rating']}/100"
                f" ({coverage['compiled_files_found']} of"
                f" {coverage['compile_database_files']} compile-database files"
                " inventoried)"
            ),
            (
                f"- Inventory translation units with commands:"
                f" {units['with_compile_command']} of {units['total']}"
            ),
            f"- Missing from scan: {len(rating['missing_from_scan'])}",
            (
                f"- Missing in excluded trees:"
                f" {len(rating['missing_in_excluded_trees'])}"
            ),
            f"- External entries: {len(rating['external_files'])}",
            f"- Uncompiled translation units: {len(rating['uncompiled_translation_units'])}",
        ]
        for path in rating["missing_in_excluded_trees"][:20]:
            lines.append(f"  - {path}")
        hidden = len(rating["missing_in_excluded_trees"]) - 20
        if hidden > 0:
            lines.append(f"  - ... and {hidden} more (see scan.json)")
        for path in rating["uncompiled_translation_units"][:20]:
            lines.append(f"  - {path}")
        hidden = len(rating["uncompiled_translation_units"]) - 20
        if hidden > 0:
            lines.append(f"  - ... and {hidden} more (see scan.json)")
        if rating["uncompiled_translation_units_by_directory"]:
            groups = ", ".join(
                f"{directory or '.'} {count}"
                for directory, count in rating[
                    "uncompiled_translation_units_by_directory"
                ].items()
            )
            lines.append(f"- Uncompiled by top-level directory: {groups}")
        if rating["database_top_level_directories"]:
            lines.append(
                "- Top-level directories with recorded commands: "
                + ", ".join(
                    directory or "."
                    for directory in rating["database_top_level_directories"]
                )
            )
        header = rating["header_coverage"]
        fraction = header["fraction"]
        percent = f"{round(100 * fraction)}%" if fraction is not None else "n/a"
        lines += [
            "",
            "### Header reachability (approximate)",
            "",
            (
                f"- Headers reachable: {header['headers_reachable']} of"
                f" {header['headers_total']} ({percent})"
            ),
            (
                f"- Include directories:"
                f" {len(header['include_directories']['under_root'])} under the"
                f" root, {len(header['include_directories']['external'])} external"
            ),
        ]
        for path in header["headers_unreachable"][:20]:
            lines.append(f"  - {path}")
        hidden = len(header["headers_unreachable"]) - 20
        if hidden > 0:
            lines.append(f"  - ... and {hidden} more (see scan.json)")
        lines += ["", "#### Header approximation limitations", ""]
        lines += [f"- {item}" for item in header["limitations"]]
        lines += ["", "### Rating limitations", ""]
        lines += [f"- {item}" for item in rating["limitations"]]
    lines += [
        "",
        "## Limitations",
        "",
        *[f"- {item}" for item in report["limitations"]],
        "",
    ]
    return "\n".join(lines)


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
