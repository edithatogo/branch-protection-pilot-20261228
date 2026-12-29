# Aurora route boarding

`routes/aurora.json` is the ordinary input to the fictional Aurora boarding
command. The command emits the passenger names in boarding order, their count,
and the remaining seats. Editing this manifest changes that observable result.
The command supports one to six distinct fictional passengers. It reuses the
received capacity evaluator: count passengers, check the six-seat capacity,
then board. It does not execute commands or other code from the manifest.

```sh
python3 -I -B scripts/route_boarding.py
python3 -I -B scripts/check_route_boarding.py
python3 -I -B -m unittest discover -s tests -v
```

The initial manifest boards `fiction-A`, `fiction-B`, then `fiction-C`, leaving
three seats. Names and their order are route data. The separate authored
`fictional-route-behavior` check requires three boarded passengers and three
remaining seats, and verifies that the boarding result preserves the manifest's
order and names. A valid two-passenger manifest can run successfully as a
consumer input while failing this narrower authored check.

The declared input is fixed at `routes/aurora.json`. Both commands reject
symlink input and read at most 4,097 bytes to enforce the 4,096-byte limit.
They report the exact manifest SHA-256 only when all input bytes have been
read; an over-budget prefix never receives a full-file digest. Invalid JSON,
duplicate keys or passengers, wrong route or capacity, and invalid operation
order retain the existing evaluator's refusal reasons.

## Independent receiving contract

After this prerequisite is received through the ordinary protected PR process,
the supervisor must freeze these three source files from that received revision:

- `scripts/check_repair_fixture.py`
- `scripts/route_boarding.py`
- `scripts/check_route_boarding.py`

The supervisor independently verifies their exact source identities before
loading the checker, and records them with its receiving receipt. It must load
the source closure outside any candidate checkout. The checker captures those
trusted source bytes at load time. Its existing-style
`verify_candidate(tree_sha, inventory, read_blob)` callback then reads the three
candidate source blobs through Repository Standards' bounded native reader and
requires byte equality before reading the ordinary route manifest. Candidate
code is never imported or executed. Any candidate change to this frozen source
closure fails the check and requires separate protected source review.

```mermaid
flowchart TD
    Source["Received source closure"] --> Check["Frozen behavior check"]
    Candidate["Retained candidate blobs"] --> Receiver["Native receiver"]
    Receiver --> Check
    Check --> Result["Behavior result and receipt"]
```

The callback returns only the `fictional-route-behavior` boolean. The central
receiver still owns the native candidate tree, exact source inputs, retention
manifest, unrelated-change preservation and fresh before/after observations.
This authored behavior check does not independently decide which passenger
edits a semantic merge ought to preserve. A later controlled conflict witness
must separately bind its expected passenger list and source edits to the
received check and inspect the actual retained candidate bytes.

## Hosted evidence and protections

The existing read-only `fictional-repair-behavior` job continues to run the
original fixture tests and checker. It also runs the new route tests, the
boarding command and the authored route checker. It retains all three original
JSON results with the actual checkout commit/tree; every command is attempted
even when another command fails, and any failure keeps the job failed. The
route-check result includes the three exact source SHA-256 identities. These
CI results describe the tested checkout and do not replace an independently
received source closure during candidate receiving.

The existing `fixtures/` inputs, received fixture checker and tests remain
unchanged. The required `fictional-gate`, its title and branch rules, and the
repository's strict protected PR process remain unchanged. The central
protected-path refusal remains in force. The ordinary route manifest is an
additional consumer feature; it does not redirect the existing fixture check.

## Priorities and acceptance

**Must:** expose actual ordered boarding behavior from the declared bounded
route input; reuse the received evaluator; preserve existing protected files
and checks; freeze the receiver's source closure independently; retain success
and refusal results with complete input and source identities.

**Should:** witness this source increment on the hosted Python runtime and
receive it through the strict fictional PR gate before using it as a frozen
consumer prerequisite.

**Could:** use a subsequent separately authored owner-branch conflict to
demonstrate candidate retention, independent behavior failure, supersession and
ordinary protected repair publication.

**Will not:** grant model admission, qualify an unattended writer, change
transaction protections or reinterpret the failed atomic transaction evidence
in Repository Standards issue #24. No actual retained repair lifecycle or live
model execution is established by this source prerequisite alone.

The authoritative implementation record remains the existing
[F03/F06/F07 conflict increment](https://github.com/edithatogo/repository-standards/blob/main/conductor/tracks/frontier_06_agent_assurance_20261113/conflict-detection-first-20261229.md).
