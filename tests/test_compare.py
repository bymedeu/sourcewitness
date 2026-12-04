import tempfile
import unittest
from pathlib import Path

from sourcewitness.audit import create
from sourcewitness.compare import MARKER, already_published, compare, scan_diff
from sourcewitness.config import Config
from sourcewitness.findings import normalize
from sourcewitness.reporting import issue_preview

A = "a" * 64
B = "b" * 64
C = "c" * 64


def candidate(**changes):
    return {
        "title": "Invalid transition",
        "category": "correctness",
        "root_cause": "state committed before validation",
        "description": "A rejected input leaves the object changed.",
        "path": "src/state.cpp",
        **changes,
    }


def finding(fingerprint, **changes):
    return {
        "title": "Invalid transition",
        "severity": "medium",
        "verification_status": "requires-investigation",
        "fingerprint": fingerprint,
        **changes,
    }


def task(task_id, state="not-investigated"):
    return {"id": task_id, "state": state}


def state(findings=None, tasks=None, revision="r0", snapshot="0" * 64, **changes):
    report = {
        "schema_version": "1.0",
        "findings": [] if findings is None else findings,
        "tasks": [] if tasks is None else tasks,
        "target": {"revision": revision, "snapshot": snapshot},
    }
    report.update(changes)
    return report


class CompareTests(unittest.TestCase):
    def test_malformed_states_rejected(self):
        for bad in [
            "not-a-dict",
            state(schema_version="0.9"),
            state(findings="not-a-list"),
            state(tasks="not-a-list"),
            state(target="not-a-dict"),
            state(target={"snapshot": "0" * 64}),
            state(target={"revision": "r0"}),
        ]:
            with self.subTest(baseline=bad), self.assertRaises(ValueError):
                compare(bad, state())
        for bad in ["not-a-dict", state(schema_version="0.9")]:
            with self.subTest(current=bad), self.assertRaises(ValueError):
                compare(state(), bad)

    def test_malformed_entries_rejected(self):
        for bad in [
            state(findings=[{"title": "missing fingerprint"}]),
            state(findings=[finding("not-hex")]),
            state(findings=[finding(A.upper())]),
            state(findings=[finding(A), finding(A)]),
            state(tasks=[{"state": "investigated"}]),
            state(tasks=[task("t"), task("t", "investigated")]),
        ]:
            with self.subTest(baseline=bad), self.assertRaises(ValueError):
                compare(bad, state())

    def test_classification(self):
        baseline = state(
            findings=[finding(A, path="src/state.cpp"), finding(B)],
            tasks=[task("context", "investigated")],
            revision="r0",
            snapshot="0" * 64,
        )
        current = state(
            findings=[finding(B), finding(C, severity="high", path="src/other.cpp")],
            tasks=[task("context", "investigated"), task("verify")],
            revision="r1",
            snapshot="1" * 64,
        )
        result = compare(baseline, current)
        self.assertEqual(
            result["resolved"],
            [
                {
                    "fingerprint": A,
                    "title": "Invalid transition",
                    "severity": "medium",
                    "verification_status": "requires-investigation",
                    "path": "src/state.cpp",
                }
            ],
        )
        self.assertEqual(
            result["new"],
            [
                {
                    "fingerprint": C,
                    "title": "Invalid transition",
                    "severity": "high",
                    "verification_status": "requires-investigation",
                    "path": "src/other.cpp",
                }
            ],
        )
        self.assertEqual(
            result["unchanged"],
            [
                {
                    "fingerprint": B,
                    "title": "Invalid transition",
                    "severity_change": None,
                    "verification_change": None,
                }
            ],
        )
        self.assertNotIn("path", result["unchanged"][0])
        self.assertEqual(result["summary"], {"resolved": 1, "new": 1, "unchanged": 1})
        self.assertEqual(
            result["target"],
            {
                "baseline_revision": "r0",
                "current_revision": "r1",
                "baseline_snapshot": "0" * 64,
                "current_snapshot": "1" * 64,
            },
        )

    def test_verification_promotion_visible(self):
        result = compare(
            state(findings=[finding(A)]),
            state(
                findings=[finding(A, severity="high", verification_status="reproduced")]
            ),
        )
        self.assertEqual(result["summary"], {"resolved": 0, "new": 0, "unchanged": 1})
        self.assertEqual(
            result["unchanged"][0]["severity_change"],
            {"from": "medium", "to": "high"},
        )
        self.assertEqual(
            result["unchanged"][0]["verification_change"],
            {"from": "requires-investigation", "to": "reproduced"},
        )

    def test_task_coverage_delta(self):
        baseline = state(
            tasks=[
                task("context", "investigated"),
                task("verify"),
                task("experiments", "investigated"),
            ]
        )
        current = state(
            tasks=[
                task("context", "investigated"),
                task("verify", "investigated"),
                task("fuzz"),
            ]
        )
        result = compare(baseline, current)
        self.assertEqual(
            result["tasks"]["changed"],
            {
                "verify": {
                    "baseline_state": "not-investigated",
                    "current_state": "investigated",
                },
                "experiments": {
                    "baseline_state": "investigated",
                    "current_state": None,
                },
                "fuzz": {"baseline_state": None, "current_state": "not-investigated"},
            },
        )
        self.assertEqual(result["tasks"]["investigated"], {"baseline": 2, "current": 2})

    def test_empty_states_and_limitations(self):
        result = compare(state(), state())
        self.assertEqual(result["resolved"], [])
        self.assertEqual(result["new"], [])
        self.assertEqual(result["unchanged"], [])
        self.assertEqual(
            result["tasks"],
            {"changed": {}, "investigated": {"baseline": 0, "current": 0}},
        )
        self.assertEqual(result["summary"], {"resolved": 0, "new": 0, "unchanged": 0})
        self.assertEqual(len(result["limitations"]), 2)
        self.assertTrue(any("fingerprints" in item for item in result["limitations"]))
        self.assertTrue(
            any("not proof it was fixed" in item for item in result["limitations"])
        )

    def test_marker_extraction(self):
        body = f"Description\n\n<!-- sourcewitness:{A} -->"
        self.assertEqual(MARKER.findall(body), [A])
        self.assertEqual(
            MARKER.findall(
                f"one <!-- sourcewitness:{B} --> two <!-- sourcewitness:{A} -->"
            ),
            [B, A],
        )
        self.assertEqual(MARKER.findall("plain text without markers"), [])
        self.assertEqual(MARKER.findall(f"<!-- sourcewitness:{'z' * 64} -->"), [])

    def test_already_published_classification(self):
        previews = [
            {"title": "Fresh bug", "body": f"evidence\n\n<!-- sourcewitness:{A} -->"},
            {"title": "Known bug", "body": f"evidence\n\n<!-- sourcewitness:{B} -->"},
        ]
        issues = [
            "unrelated existing issue",
            f"previously filed\n\n<!-- sourcewitness:{B} -->",
            f"other tracker copy\n\n<!-- sourcewitness:{C} -->",
        ]
        result = already_published(previews, issues)
        self.assertEqual(result["new"], [previews[0]])
        self.assertEqual(
            result["duplicates"],
            [
                {
                    "preview_title": "Known bug",
                    "fingerprint": B,
                    "existing_issue_index": 1,
                }
            ],
        )

    def test_duplicate_maps_to_smallest_issue_index(self):
        previews = [{"title": "Known bug", "body": f"<!-- sourcewitness:{A} -->"}]
        issues = [
            "unrelated",
            f"second copy\n\n<!-- sourcewitness:{A} -->",
            f"third copy\n\n<!-- sourcewitness:{A} -->",
        ]
        result = already_published(previews, issues)
        self.assertEqual(result["new"], [])
        self.assertEqual(
            result["duplicates"],
            [
                {
                    "preview_title": "Known bug",
                    "fingerprint": A,
                    "existing_issue_index": 1,
                }
            ],
        )

    def test_already_published_rejects_malformed_input(self):
        valid = {"title": "Fresh bug", "body": f"<!-- sourcewitness:{A} -->"}
        for previews, issues in [
            ("not-a-list", []),
            ([], "not-a-list"),
            (["not-a-dict"], []),
            ([{"body": f"<!-- sourcewitness:{A} -->"}], []),
            ([{"title": "Fresh bug"}], []),
            ([{"title": "Fresh bug", "body": "no marker"}], []),
            ([{"title": "Fresh bug", "body": 7}], []),
            (
                [
                    {
                        "title": "Fresh bug",
                        "body": (
                            f"two\n<!-- sourcewitness:{A} --><!-- sourcewitness:{B} -->"
                        ),
                    }
                ],
                [],
            ),
            ([valid], [7]),
        ]:
            with self.subTest(previews=previews), self.assertRaises(ValueError):
                already_published(previews, issues)

    def test_real_audit_states(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.cpp").write_text("int main() {}\n")
            baseline = create(root, Config())
            baseline["findings"] = [normalize(candidate())]
            current = create(root, Config())
            current["findings"] = [
                normalize(
                    candidate(
                        verification_status="reproduced",
                        evidence=["reproducer fails"],
                    )
                ),
                normalize(candidate(root_cause="different repair")),
            ]
        result = compare(baseline, current)
        self.assertEqual(result["summary"], {"resolved": 0, "new": 1, "unchanged": 1})
        self.assertEqual(
            result["unchanged"][0]["verification_change"],
            {"from": "requires-investigation", "to": "reproduced"},
        )
        self.assertEqual(
            result["new"][0]["fingerprint"],
            normalize(candidate(root_cause="different repair"))["fingerprint"],
        )

    def test_real_previews_classified(self):
        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp)
            (root / "a.cpp").write_text("int main() {}\n")
            report = create(root, Config())
            report["findings"] = [
                normalize(
                    candidate(
                        severity="high",
                        verification_status="reproduced",
                        evidence=["reproducer fails"],
                    )
                )
            ]
        previews = issue_preview(report, "example/repo")
        self.assertEqual(already_published(previews, [])["new"], previews)
        result = already_published(previews, [previews[0]["body"]])
        self.assertEqual(result["new"], [])
        self.assertEqual(result["duplicates"][0]["existing_issue_index"], 0)


def scan_report(
    files, rating=None, revision=None, snapshot="0" * 64, status="complete"
):
    return {
        "schema_version": "1.0",
        "status": status,
        "target": {"revision": revision, "snapshot": snapshot},
        "repository": {
            "files": [{"path": path, "role": "translation-unit"} for path in files]
        },
        "rating": rating,
    }


class ScanDiffTests(unittest.TestCase):
    def test_reports_added_and_removed_files(self):
        before = scan_report(["a.cc", "b.cc"])
        after = scan_report(["b.cc", "c.cc"], snapshot="1" * 64)
        result = scan_diff(before, after)
        self.assertEqual(result["files"]["added"], ["c.cc"])
        self.assertEqual(result["files"]["removed"], ["a.cc"])
        self.assertEqual(result["files"]["unchanged"], 1)
        self.assertTrue(result["changed"])
        self.assertEqual(result["rating"]["before"], None)
        self.assertEqual(result["rating"]["after"], None)
        self.assertEqual(result["target"]["before_snapshot"], "0" * 64)
        self.assertEqual(result["target"]["after_snapshot"], "1" * 64)

    def test_identical_reports_are_unchanged(self):
        before = scan_report(["a.cc"])
        result = scan_diff(before, scan_report(["a.cc"]))
        self.assertFalse(result["changed"])
        self.assertEqual(result["summary"]["files_added"], 0)
        self.assertEqual(result["summary"]["newly_uncompiled_translation_units"], 0)

    def test_rating_transitions(self):
        rated = {
            "rating": 100,
            "missing_from_scan": ["x.cc"],
            "uncompiled_translation_units": ["y.cc"],
        }
        before = scan_report(["a.cc"])
        after = scan_report(["a.cc"], rating=rated)
        result = scan_diff(before, after)
        self.assertTrue(result["changed"])
        self.assertEqual(result["rating"]["before"], None)
        self.assertEqual(result["rating"]["after"], 100)
        self.assertEqual(result["rating"]["newly_missing_from_scan"], ["x.cc"])
        self.assertEqual(
            result["rating"]["newly_uncompiled_translation_units"], ["y.cc"]
        )
        reverse = scan_diff(after, before)
        self.assertEqual(reverse["rating"]["resolved_missing_from_scan"], ["x.cc"])
        self.assertEqual(
            reverse["rating"]["resolved_uncompiled_translation_units"], ["y.cc"]
        )

    def test_header_and_context_changes_are_detected(self):
        import json
        import tempfile

        from sourcewitness.scan import create as scan

        with tempfile.TemporaryDirectory() as temp:
            root = Path(temp) / "target"
            (root / "src").mkdir(parents=True)
            (root / "include").mkdir()
            (root / "src/a.cpp").write_text("int a();")
            (root / "include/a.hpp").write_text("int a();")
            db = Path(temp) / "commands.json"
            entry = {
                "directory": str(root),
                "file": "src/a.cpp",
                "arguments": ["clang++", "-c", "src/a.cpp"],
            }
            db.write_text(json.dumps([entry]))
            before = scan(root, [db])
            entry["arguments"].insert(1, "-Iinclude")
            db.write_text(json.dumps([entry]))
            after = scan(root, [db])
            result = scan_diff(before, after)
            self.assertTrue(result["changed"])
            self.assertIsNotNone(result["rating"]["header_coverage_change"])
            self.assertIsNotNone(result["compile_databases_change"])
            entry["arguments"].insert(1, "-DLEVEL=2")
            db.write_text(json.dumps([entry]))
            third = scan(root, [db])
            self.assertTrue(scan_diff(after, third)["changed"])
            self.assertEqual(
                scan_diff(third, dict(third, wall_seconds=999))["changed"], False
            )

    def test_malformed_scan_reports_rejected(self):
        good = scan_report(["a.cc"])
        for bad in [
            None,
            {},
            {"schema_version": "2.0"},
            {"schema_version": "1.0", "repository": {"files": []}},
            {
                "schema_version": "1.0",
                "status": "complete",
                "repository": {"files": []},
                "rating": None,
            },
            {
                "schema_version": "1.0",
                "status": "complete",
                "target": {"revision": None, "snapshot": "0" * 64},
                "repository": {"files": [{"path": "", "role": "other"}]},
                "rating": None,
            },
            {
                "schema_version": "1.0",
                "status": "complete",
                "target": {"revision": None, "snapshot": "0" * 64},
                "repository": {
                    "files": [
                        {"path": "a.cc", "role": "translation-unit"},
                        {"path": "a.cc", "role": "translation-unit"},
                    ]
                },
                "rating": None,
            },
        ]:
            with self.subTest(candidate=bad), self.assertRaises(ValueError):
                scan_diff(bad, good)

    def test_cli_exit_codes(self):
        import contextlib
        import io
        import json
        import tempfile

        from sourcewitness.cli import main

        with tempfile.TemporaryDirectory() as temp:
            first = Path(temp) / "first.json"
            second = Path(temp) / "second.json"
            first.write_text(json.dumps(scan_report(["a.cc"])), encoding="utf-8")
            second.write_text(json.dumps(scan_report(["a.cc"])), encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(main(["scan-diff", str(first), str(second)]), 0)
            third = Path(temp) / "third.json"
            third.write_text(
                json.dumps(scan_report(["a.cc", "b.cc"], snapshot="1" * 64)),
                encoding="utf-8",
            )
            with contextlib.redirect_stdout(io.StringIO()) as captured:
                self.assertEqual(main(["scan-diff", str(first), str(third)]), 3)
            result = json.loads(captured.getvalue())
            self.assertEqual(result["summary"]["files_added"], 1)
            with contextlib.redirect_stderr(io.StringIO()):
                self.assertEqual(
                    main(["scan-diff", str(first), str(first / "absent.json")]), 2
                )


if __name__ == "__main__":
    unittest.main()
