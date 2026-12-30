"""Frozen behavior check for the authored three-passenger Aurora route."""
import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
CHECK_NAME = "fictional-route-behavior"
SOURCE_PATHS = (
    "scripts/check_repair_fixture.py",
    "scripts/route_boarding.py",
    "scripts/check_route_boarding.py",
)
# The supervisor loads this closure from independently received source before
# reading a candidate. Candidate source is compared as bytes and never imported.
FROZEN_SOURCES = {path: (ROOT / path).read_bytes() for path in SOURCE_PATHS}
SPEC = importlib.util.spec_from_file_location(
    "frozen_route_boarding", ROOT / "scripts/route_boarding.py"
)
BOARDING = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(BOARDING)
FixtureError = BOARDING.FixtureError


def check(raw):
    result = BOARDING.board(raw)
    manifest = json.loads(raw.decode("utf-8"))
    expected = {"route": "Aurora", "boarded_passengers": manifest["passengers"],
                "boarded_count": 3, "remaining_seats": 3}
    if result != expected:
        raise FixtureError("authored_result_mismatch")
    return result


def check_sources(read_blob):
    for path, expected in FROZEN_SOURCES.items():
        if read_blob(path) != expected:
            raise FixtureError("candidate_source_changed")


def verify_candidate(candidate_tree, files, read_blob):
    """Fit the existing receiver interface using only its bounded blob reader."""
    try:
        check_sources(read_blob)
        check(read_blob(BOARDING.INPUT_PATH))
    except (FixtureError, KeyError, OSError):
        return {CHECK_NAME: False}
    return {CHECK_NAME: True}


def main():
    raw = None
    report = {"schema_version": 1, "check": CHECK_NAME,
              "scope": "authored_three_passenger_route", "status": "fail", "reason": None,
              "source_sha256": {path: hashlib.sha256(raw).hexdigest()
                                for path, raw in FROZEN_SOURCES.items()}}

    def read_source(path):
        source = ROOT / path
        if source.resolve() != source or not source.is_file():
            raise FixtureError("candidate_source_changed")
        with source.open("rb") as stream:
            return stream.read(65537)

    try:
        check_sources(read_source)
        raw = BOARDING.read_manifest()
        report["boarding"] = check(raw)
        report["status"] = "pass"
    except (FixtureError, OSError) as error:
        report["reason"] = str(error) if isinstance(error, FixtureError) else "route_unavailable"
    report.update(BOARDING.input_identity(raw))
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
