"""Board the ordinary Aurora route manifest using the received capacity rules."""
import hashlib
import importlib.util
import json
from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
INPUT_PATH = "routes/aurora.json"
SPEC = importlib.util.spec_from_file_location(
    "route_boarding_rules", ROOT / "scripts/check_repair_fixture.py"
)
RULES = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(RULES)
FixtureError = RULES.FixtureError
MAX_BYTES = RULES.MAX_BYTES


def board(raw):
    """Return the ordered boarding result; the manifest is data, never code."""
    count, remaining = RULES.evaluate(raw)
    manifest = json.loads(raw.decode("utf-8"))
    return {"route": manifest["route"], "boarded_passengers": manifest["passengers"],
            "boarded_count": count, "remaining_seats": remaining}


def read_manifest():
    """Read only this command's declared ordinary input, with a bounded read."""
    path = ROOT / INPUT_PATH
    if path.resolve() != path or not path.is_file():
        raise FixtureError("route_path")
    with path.open("rb") as stream:
        return stream.read(MAX_BYTES + 1)


def input_identity(raw):
    complete = raw is not None and len(raw) <= MAX_BYTES
    return {"manifest_path": INPUT_PATH,
            "observed_manifest_bytes": len(raw) if raw is not None else None,
            "manifest_bytes_complete": complete,
            "manifest_sha256": hashlib.sha256(raw).hexdigest() if complete else None}


def main():
    raw = None
    report = {"schema_version": 1, "operation": "board-fictional-route",
              "status": "fail", "reason": None}
    try:
        raw = read_manifest()
        report["boarding"] = board(raw)
        report["status"] = "pass"
    except (FixtureError, OSError) as error:
        report["reason"] = str(error) if isinstance(error, FixtureError) else "route_unavailable"
    report.update(input_identity(raw))
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
