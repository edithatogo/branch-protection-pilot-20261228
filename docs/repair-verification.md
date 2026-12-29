# Fictional repair behavior prerequisite

The authored Aurora fixture boards three fictional passengers, leaving three
seats. Its executable behavior counts passengers, checks the six-seat capacity,
then boards. Reordered or missing steps, duplicate passengers, over-capacity
manifests and a plausible but incorrect two-passenger result are refused.
The input is bounded to 4,096 bytes and contains no real passenger information.

Run the repository-owned checks with the installed Python standard library:

```sh
python3 -I -B -m unittest discover -s tests -p 'test_repair_fixture.py' -v
python3 -I -B scripts/check_repair_fixture.py
```

The separate `fictional-repair-behavior` workflow retains the original result,
checker and fixture digests, and actual checkout commit/tree. It has read-only
repository permissions, does not retain checkout credentials, and runs only
for default-branch pushes or owner-authored same-repository `fiction/*` PRs.
The existing `fictional-gate` workflow and repository protections are unchanged.
The Renovate onboarding PR remains outside that existing fictional lane.

## Independent candidate receiving

This change is a consumer-check prerequisite. After its ordinary protected
receiving, freeze that received checker revision and SHA-256 independently of
any proposed candidate. Its `verify_candidate(tree_sha, inventory, read_blob)`
function fits the existing Repository Standards `receive_candidate` verifier
interface and returns only the `fictional-repair-behavior` boolean check.
The callback reads the fixture through the receiver's bounded blob reader; it
does not check out a candidate or execute candidate-owned code.

Use the actual received Repository Standards implementation after #778 is
received. An independently trusted supervisor must bind the checker identity,
required check name, retained manifest, original source commits, candidate tree,
queue/policy identities and fresh head/base observations. The existing receiver
owns native reconstruction, unrelated-file preservation and stale/superseded
handling. A green workflow running a candidate's checker does not replace that
independent frozen checker.

The next qualification step is an explicitly authored isolated conflict,
retained proposal bytes and a receiving receipt on the frozen consumer check.
Any later owner-directed repair PR still needs its own exact source identity,
fresh observations, ordinary checks, review and protected merge. This fixture
does not qualify an unattended writer, confer model admission, or establish
atomic source-head/target-base mutation. The failed transaction evidence in
Repository Standards issue #24 remains a separate prerequisite.

The authoritative implementation record is the existing
[F03/F06/F07 conflict increment](https://github.com/edithatogo/repository-standards/blob/main/conductor/tracks/frontier_06_agent_assurance_20261113/conflict-detection-first-20261229.md).
