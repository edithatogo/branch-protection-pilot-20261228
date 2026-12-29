# Fictional manifest pilot

This isolated test repository demonstrates how GitHub enforces a required status check on an up-to-date pull request. All passenger counts and routes are fictional.

The required job reads the pull request event. It accepts a fictional manifest with one to six passengers from an owner-created test branch. It does not check out code, use secrets, or write to the repository. A failing check is intentional for the over-capacity case.

Each fictional route uses a separate file so a change to the target branch can test freshness without a text conflict.

The Aurora boarding command reads the ordinary manifest in `routes/aurora.json`
and reports the ordered fictional passenger list, boarded count and remaining
seats. Run `python3 -I -B scripts/route_boarding.py`; see
[Aurora route boarding](docs/route-boarding.md) for its bounded input contract,
behavior checks and independent candidate-receiving prerequisite.
