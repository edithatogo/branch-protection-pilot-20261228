"""Behavioral tests for the authored fictional boarding fixture."""
from copy import deepcopy
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SPEC = importlib.util.spec_from_file_location(
    "repair_fixture", ROOT / "scripts/check_repair_fixture.py"
)
CHECKER = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(CHECKER)


class RepairFixtureTests(unittest.TestCase):
    def setUp(self):
        self.value = {
            "route": "Aurora",
            "passengers": ["fiction-A", "fiction-B", "fiction-C"],
            "capacity": 6,
            "steps": ["count", "capacity", "board"],
        }

    def encoded(self, value=None):
        return json.dumps(self.value if value is None else value).encode()

    def test_authored_manifest_boards_three_and_leaves_three_seats(self):
        self.assertEqual(CHECKER.evaluate(self.encoded()), (3, 3))

    def test_capacity_must_be_checked_before_boarding(self):
        self.value["steps"] = ["count", "board", "capacity"]
        with self.assertRaisesRegex(CHECKER.FixtureError, "step_order"):
            CHECKER.evaluate(self.encoded())

    def test_count_must_precede_capacity(self):
        self.value["steps"] = ["capacity", "count", "board"]
        with self.assertRaisesRegex(CHECKER.FixtureError, "step_order"):
            CHECKER.evaluate(self.encoded())

    def test_over_capacity_is_refused(self):
        self.value["passengers"] = [f"fiction-{n}" for n in range(7)]
        with self.assertRaisesRegex(CHECKER.FixtureError, "capacity"):
            CHECKER.evaluate(self.encoded())

    def test_duplicate_passengers_are_refused(self):
        self.value["passengers"].append("fiction-A")
        with self.assertRaisesRegex(CHECKER.FixtureError, "passengers"):
            CHECKER.evaluate(self.encoded())

    def test_steps_cannot_be_omitted_duplicated_or_invented(self):
        for steps in (["count", "board"], ["count", "capacity", "capacity"],
                      ["count", "capacity", "launch"]):
            with self.subTest(steps=steps):
                self.value["steps"] = steps
                with self.assertRaises(CHECKER.FixtureError):
                    CHECKER.evaluate(self.encoded())

    def test_wrong_shape_and_ambiguous_json_are_refused(self):
        for raw in (b"[]", b"{}", b'{"route":"Aurora","route":"Cobalt"}',
                    b"{broken", b"\xff", b" " * 4097):
            with self.subTest(raw=raw[:30]):
                with self.assertRaises(CHECKER.FixtureError):
                    CHECKER.evaluate(raw)

    def test_route_capacity_and_passenger_types_are_checked(self):
        for key, value in (("route", "Cobalt"), ("capacity", True),
                           ("capacity", 7), ("passengers", []),
                           ("passengers", [1]), ("passengers", [""])):
            with self.subTest(key=key, value=value):
                candidate = deepcopy(self.value)
                candidate[key] = value
                with self.assertRaises(CHECKER.FixtureError):
                    CHECKER.evaluate(self.encoded(candidate))

    def test_receiver_callback_reads_only_fixture_and_preserves_exact_check_name(self):
        reads = []

        def read_blob(path):
            reads.append(path)
            return self.encoded()

        self.assertEqual(CHECKER.verify_candidate("tree", {}, read_blob),
                         {"fictional-repair-behavior": True})
        self.assertEqual(reads, ["fixtures/repair.json"])

    def test_receiver_rejects_plausible_but_wrong_passenger_count(self):
        self.value["passengers"].pop()
        self.assertEqual(CHECKER.evaluate(self.encoded()), (2, 4))
        self.assertEqual(CHECKER.verify_candidate("tree", {}, lambda _: self.encoded()),
                         {"fictional-repair-behavior": False})

    def test_receiver_keeps_failed_behavior_false(self):
        self.value["steps"] = ["count", "board", "capacity"]
        self.assertEqual(CHECKER.verify_candidate("tree", {}, lambda _: self.encoded()),
                         {"fictional-repair-behavior": False})

    def test_repository_fixture_passes_the_same_callback(self):
        self.assertEqual(CHECKER.verify_candidate(
            "tree", {}, lambda path: (ROOT / path).read_bytes()),
            {"fictional-repair-behavior": True})

    def test_oversized_cli_input_does_not_claim_a_full_fixture_digest(self):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            (root / "fixtures").mkdir()
            shutil.copyfile(ROOT / "scripts/check_repair_fixture.py",
                            root / "scripts/check_repair_fixture.py")
            (root / "fixtures/repair.json").write_bytes(b" " * 8192)
            completed = subprocess.run(
                [sys.executable, "-I", "-B", "scripts/check_repair_fixture.py"],
                cwd=root, capture_output=True, timeout=10)
            self.assertEqual(completed.returncode, 1)
            report = json.loads(completed.stdout)
            self.assertEqual(report["reason"], "fixture_budget")
            self.assertIsNone(report["fixture_sha256"])
            self.assertFalse(report["fixture_bytes_complete"])
            self.assertEqual(report["observed_fixture_bytes"], 4097)


if __name__ == "__main__":
    unittest.main()
