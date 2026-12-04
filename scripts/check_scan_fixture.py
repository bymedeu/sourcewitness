"""Assert the CI scan of examples/compile-db-sample matches the fixture contract."""

import json
import sys
from pathlib import Path

report = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
assert report["schema_version"] == "1.0", report.get("schema_version")
assert report["status"] == "complete", report.get("status")
assert report["target"]["snapshot"], report["target"]
rating = report["rating"]
assert isinstance(rating, dict), rating
assert rating["rating"] == 100, rating["rating"]
assert sorted(rating["matched_files"]) == ["main.cpp", "util.cpp"], rating[
    "matched_files"
]
assert rating["missing_from_scan"] == [], rating["missing_from_scan"]
assert rating["missing_in_excluded_trees"] == [], rating["missing_in_excluded_trees"]
assert rating["uncompiled_translation_units"] == [], rating[
    "uncompiled_translation_units"
]
assert report["repository"]["translation_units"] == 2, report["repository"]
assert report["repository"]["headers"] == 1, report["repository"]
header = rating["header_coverage"]
assert header["headers_total"] == 1, header
assert header["headers_reachable"] == 1, header
print("compile-db-sample scan fixture verified")
