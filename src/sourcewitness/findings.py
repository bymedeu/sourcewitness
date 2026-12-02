"""Finding validation, stable root-cause fingerprints and deduplication."""

import hashlib
from pathlib import PurePosixPath

STATES = {
    "reproduced",
    "source-verified",
    "specification-verified",
    "performance-verified",
    "independently-verified",
    "self-verified",
    "supported",
    "requires-investigation",
    "false-positive",
    "duplicate",
    "informational",
}
VERIFIED = {
    "reproduced",
    "source-verified",
    "specification-verified",
    "performance-verified",
    "independently-verified",
    "self-verified",
}
SEVERITIES = {"critical", "high", "medium", "low", "informational"}


def normalize(candidate: dict) -> dict:
    result = dict(candidate)
    for name in ("title", "category", "root_cause", "description"):
        if not isinstance(result.get(name), str) or not result[name].strip():
            raise ValueError(f"finding requires nonempty {name}")
    path = result.get("path", "")
    if (
        not isinstance(path, str)
        or "\\" in path
        or ":" in path
        or PurePosixPath(path).is_absolute()
        or ".." in PurePosixPath(path).parts
    ):
        raise ValueError("finding path must be repository-relative")
    result.setdefault("severity", "informational")
    if "line" in result and (type(result["line"]) is not int or result["line"] < 1):
        raise ValueError("line must be a positive integer")
    result.setdefault("confidence", "uncertain")
    result.setdefault("verification_status", "requires-investigation")
    if (
        result["severity"] not in SEVERITIES
        or result["verification_status"] not in STATES
        or result["confidence"] not in {"uncertain", "supported", "strong"}
    ):
        raise ValueError("invalid finding classification")
    if result["verification_status"] in VERIFIED and not result.get("evidence"):
        raise ValueError("verified finding requires evidence")
    if "evidence" in result and (
        not isinstance(result["evidence"], list)
        or any(not isinstance(item, str) for item in result["evidence"])
    ):
        raise ValueError("evidence must be an array of strings")
    material = "\0".join(
        [result.get("component", path), result["category"], result["root_cause"]]
    )
    result["fingerprint"] = hashlib.sha256(material.encode()).hexdigest()
    result.setdefault("id", "SW-" + result["fingerprint"][:12])
    result["schema_version"] = "1.0"
    return result


def deduplicate(candidates: list[dict]) -> list[dict]:
    groups = {}
    for item in candidates:
        finding = normalize(item)
        key = finding["fingerprint"]
        if key in groups:
            previous = groups[key]
            if (
                finding["verification_status"] in VERIFIED
                and previous["verification_status"] not in VERIFIED
            ):
                finding["related_locations"] = previous.get("related_locations", [])
                finding["verification_history"] = previous.get(
                    "verification_history", []
                ) + [{"verification_status": previous["verification_status"]}]
                groups[key] = finding
            groups[key].setdefault("related_locations", []).append(
                {"path": finding.get("path"), "line": finding.get("line")}
            )
        else:
            groups[key] = finding
    return list(groups.values())
