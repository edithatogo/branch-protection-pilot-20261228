"""Repository-owned behavior for one authored fictional boarding fixture."""
import hashlib
import json
from pathlib import Path


CHECK_NAME = "fictional-repair-behavior"
FIXTURE_PATH = "fixtures/repair.json"
MAX_BYTES = 4096


class FixtureError(ValueError):
    """A fixed refusal reason; no fixture content is included."""


def _unique(pairs):
    value = {}
    for key, item in pairs:
        if key in value:
            raise FixtureError("duplicate_key")
        value[key] = item
    return value


def evaluate(raw):
    """Execute the bounded count/capacity/board rules, without executing input code."""
    if type(raw) is not bytes or not 0 < len(raw) <= MAX_BYTES:
        raise FixtureError("fixture_budget")
    try:
        value = json.loads(raw.decode("utf-8"), object_pairs_hook=_unique)
    except (UnicodeError, json.JSONDecodeError, RecursionError):
        raise FixtureError("invalid_json") from None
    if type(value) is not dict or set(value) != {"route", "passengers", "capacity", "steps"}:
        raise FixtureError("fixture_shape")
    if value["route"] != "Aurora" or type(value["capacity"]) is not int or value["capacity"] != 6:
        raise FixtureError("route_or_capacity")
    passengers = value["passengers"]
    if (type(passengers) is not list or not passengers
            or any(type(item) is not str or not item.startswith("fiction-")
                   or not 8 <= len(item) <= 32 for item in passengers)
            or len(set(passengers)) != len(passengers)):
        raise FixtureError("passengers")
    steps = value["steps"]
    if (type(steps) is not list or len(steps) != 3
            or any(type(step) is not str for step in steps)
            or set(steps) != {"count", "capacity", "board"}):
        raise FixtureError("steps")
    counted, capacity_checked, boarded = None, False, None
    for step in steps:
        if step == "count":
            counted = len(passengers)
        elif step == "capacity":
            if counted is None:
                raise FixtureError("step_order")
            if counted > value["capacity"]:
                raise FixtureError("capacity")
            capacity_checked = True
        else:
            if not capacity_checked:
                raise FixtureError("step_order")
            boarded = counted
    return boarded, value["capacity"] - boarded


def verify_candidate(candidate_tree, files, read_blob):
    """Adapter for the existing retained-candidate receiver's bounded blob reader.

    The receiver binds the tree and inventory. Its trusted supervisor must load
    this checker from an independently received revision, never from a candidate.
    """
    try:
        passed = evaluate(read_blob(FIXTURE_PATH)) == (3, 3)
    except FixtureError:
        passed = False
    return {CHECK_NAME: passed}


def main():
    root = Path(__file__).resolve().parents[1]
    path = root / FIXTURE_PATH
    raw = None
    report = {"schema_version": 1, "check": CHECK_NAME, "status": "fail", "reason": None,
              "checker_sha256": hashlib.sha256(Path(__file__).read_bytes()).hexdigest()}
    try:
        if path.resolve() != path or not path.is_file():
            raise FixtureError("fixture_path")
        with path.open("rb") as stream:
            raw = stream.read(MAX_BYTES + 1)
        if evaluate(raw) != (3, 3):
            raise FixtureError("authored_result_mismatch")
        report["status"] = "pass"
    except (FixtureError, OSError) as error:
        report["reason"] = str(error) if isinstance(error, FixtureError) else "fixture_unavailable"
    complete = raw is not None and len(raw) <= MAX_BYTES
    report["observed_fixture_bytes"] = len(raw) if raw is not None else None
    report["fixture_bytes_complete"] = complete
    report["fixture_sha256"] = hashlib.sha256(raw).hexdigest() if complete else None
    print(json.dumps(report, sort_keys=True))
    return 0 if report["status"] == "pass" else 1


if __name__ == "__main__":
    raise SystemExit(main())
