"""Observable route behavior and independently frozen candidate verification."""
import hashlib
import importlib.util
import json
from pathlib import Path
import shutil
import subprocess
import sys
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]
SOURCE_PATHS = (
    "scripts/check_repair_fixture.py",
    "scripts/route_boarding.py",
    "scripts/check_route_boarding.py",
)


def load(path, name):
    spec = importlib.util.spec_from_file_location(name, ROOT / path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


BOARDING = load("scripts/route_boarding.py", "route_boarding_tests")
CHECKER = load("scripts/check_route_boarding.py", "route_checker_tests")


class RouteBoardingTests(unittest.TestCase):
    def setUp(self):
        self.value = {
            "route": "Aurora",
            "passengers": ["fiction-A", "fiction-B", "fiction-C"],
            "capacity": 6,
            "steps": ["count", "capacity", "board"],
        }

    def raw(self):
        return json.dumps(self.value).encode()

    def blobs(self):
        return {**{path: (ROOT / path).read_bytes() for path in SOURCE_PATHS},
                "routes/aurora.json": self.raw()}

    def test_manifest_produces_ordered_boarding_and_remaining_seats(self):
        self.assertEqual(BOARDING.board(self.raw()), {
            "route": "Aurora", "boarded_passengers": self.value["passengers"],
            "boarded_count": 3, "remaining_seats": 3,
        })

    def test_ordinary_route_data_changes_observable_boarding_order_and_names(self):
        self.value["passengers"] = ["fiction-Cedar", "fiction-Aster", "fiction-B"]
        result = BOARDING.board(self.raw())
        self.assertEqual(result["boarded_passengers"], self.value["passengers"])
        self.assertEqual((result["boarded_count"], result["remaining_seats"]), (3, 3))

    def test_consumer_supports_each_valid_passenger_count(self):
        for count in range(1, 7):
            with self.subTest(count=count):
                self.value["passengers"] = [f"fiction-{number}" for number in range(count)]
                result = BOARDING.board(self.raw())
                self.assertEqual((result["boarded_count"], result["remaining_seats"]),
                                 (count, 6 - count))

    def test_consumer_keeps_received_order_capacity_and_uniqueness_rules(self):
        cases = [
            ({"steps": ["count", "board", "capacity"]}, "step_order"),
            ({"passengers": [f"fiction-{number}" for number in range(7)]}, "capacity"),
            ({"passengers": ["fiction-A", "fiction-A"]}, "passengers"),
        ]
        for change, reason in cases:
            with self.subTest(reason=reason):
                raw = json.dumps({**self.value, **change}).encode()
                with self.assertRaisesRegex(BOARDING.FixtureError, reason):
                    BOARDING.board(raw)

    def test_consumer_rejects_ambiguous_invalid_and_oversized_inputs(self):
        for raw in (b'{}', b'[]', b'{"route":"Aurora","route":"Aurora"}',
                    b'\xff', b' ' * 4097):
            with self.subTest(raw=raw[:40]):
                with self.assertRaises(BOARDING.FixtureError):
                    BOARDING.board(raw)

    def test_receiver_checks_only_fixed_source_closure_then_route_data(self):
        blobs, reads = self.blobs(), []

        def read_blob(path):
            reads.append(path)
            return blobs[path]

        self.assertEqual(CHECKER.verify_candidate("tree", {}, read_blob),
                         {"fictional-route-behavior": True})
        self.assertEqual(reads, [*SOURCE_PATHS, "routes/aurora.json"])

    def test_receiver_retains_the_scoped_three_passenger_requirement(self):
        self.value["passengers"].pop()
        self.assertEqual(BOARDING.board(self.raw())["boarded_count"], 2)
        self.assertEqual(CHECKER.verify_candidate("tree", {}, self.blobs().__getitem__),
                         {"fictional-route-behavior": False})

    def test_receiver_rejects_candidate_source_changes_before_reading_data(self):
        for path in SOURCE_PATHS:
            with self.subTest(path=path):
                blobs, reads = self.blobs(), []
                blobs[path] += b"\nraise RuntimeError('candidate code must not run')\n"

                def read_blob(name):
                    reads.append(name)
                    return blobs[name]

                self.assertEqual(CHECKER.verify_candidate("tree", {}, read_blob),
                                 {"fictional-route-behavior": False})
                self.assertNotIn("routes/aurora.json", reads)

    def test_receiver_rejects_missing_blobs_and_invalid_route_behavior(self):
        for missing in (*SOURCE_PATHS, "routes/aurora.json"):
            with self.subTest(missing=missing):
                blobs = self.blobs()
                del blobs[missing]
                self.assertEqual(CHECKER.verify_candidate("tree", {}, blobs.__getitem__),
                                 {"fictional-route-behavior": False})
        self.value["steps"] = ["board", "capacity", "count"]
        self.assertEqual(CHECKER.verify_candidate("tree", {}, self.blobs().__getitem__),
                         {"fictional-route-behavior": False})

    def test_repository_route_is_an_actual_consumer_input(self):
        raw = (ROOT / "routes/aurora.json").read_bytes()
        configured_passengers = json.loads(raw)["passengers"]
        self.assertEqual(BOARDING.board(raw)["boarded_passengers"], configured_passengers)
        self.assertEqual(CHECKER.verify_candidate(
            "tree", {}, lambda path: (ROOT / path).read_bytes()),
            {"fictional-route-behavior": True})

    def run_cli(self, command, raw, *, symlink=False):
        with tempfile.TemporaryDirectory() as directory:
            root = Path(directory)
            (root / "scripts").mkdir()
            (root / "routes").mkdir()
            for path in SOURCE_PATHS:
                shutil.copyfile(ROOT / path, root / path)
            manifest = root / "routes/aurora.json"
            if symlink:
                other = root / "other.json"
                other.write_bytes(raw)
                manifest.symlink_to(other)
            else:
                manifest.write_bytes(raw)
            before = {path: (root / path).read_bytes() for path in SOURCE_PATHS}
            completed = subprocess.run(
                [sys.executable, "-I", "-B", command], cwd=root,
                capture_output=True, timeout=10)
            self.assertEqual(completed.stderr, b"")
            self.assertEqual(before, {path: (root / path).read_bytes() for path in SOURCE_PATHS})
            self.assertEqual(manifest.read_bytes(), raw)
            return completed.returncode, json.loads(completed.stdout)

    def test_actual_cli_uses_ordinary_manifest_and_reports_exact_complete_input(self):
        self.value["passengers"] = ["fiction-Aster", "fiction-B", "fiction-Cedar"]
        raw = self.raw()
        code, report = self.run_cli("scripts/route_boarding.py", raw)
        self.assertEqual(code, 0)
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["boarding"]["boarded_passengers"], self.value["passengers"])
        self.assertEqual(report["manifest_sha256"], hashlib.sha256(raw).hexdigest())
        self.assertEqual(report["observed_manifest_bytes"], len(raw))
        self.assertTrue(report["manifest_bytes_complete"])

    def test_actual_verifier_cli_reports_frozen_source_and_behavior(self):
        code, report = self.run_cli("scripts/check_route_boarding.py", self.raw())
        self.assertEqual(code, 0)
        self.assertEqual(report["check"], "fictional-route-behavior")
        self.assertEqual(report["status"], "pass")
        self.assertEqual(report["source_sha256"], {
            path: hashlib.sha256((ROOT / path).read_bytes()).hexdigest()
            for path in SOURCE_PATHS
        })

    def test_actual_verifier_cli_preserves_wrong_count_refusal(self):
        self.value["passengers"].pop()
        code, report = self.run_cli("scripts/check_route_boarding.py", self.raw())
        self.assertEqual(code, 1)
        self.assertEqual(report["reason"], "authored_result_mismatch")
        self.assertEqual(report["status"], "fail")

    def test_actual_clis_do_not_claim_prefix_digest_for_oversized_manifest(self):
        for command in ("scripts/route_boarding.py", "scripts/check_route_boarding.py"):
            with self.subTest(command=command):
                code, report = self.run_cli(command, b" " * 8192)
                self.assertEqual(code, 1)
                self.assertEqual(report["reason"], "fixture_budget")
                self.assertEqual(report["observed_manifest_bytes"], 4097)
                self.assertFalse(report["manifest_bytes_complete"])
                self.assertIsNone(report["manifest_sha256"])

    def test_actual_clis_refuse_symlink_input_without_claiming_its_bytes(self):
        for command in ("scripts/route_boarding.py", "scripts/check_route_boarding.py"):
            with self.subTest(command=command):
                code, report = self.run_cli(command, self.raw(), symlink=True)
                self.assertEqual(code, 1)
                self.assertEqual(report["reason"], "route_path")
                self.assertIsNone(report["observed_manifest_bytes"])
                self.assertIsNone(report["manifest_sha256"])


if __name__ == "__main__":
    unittest.main()
