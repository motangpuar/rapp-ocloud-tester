# MEMORIES.md

## Current Status
- 2026-12-31: branch `refactor/project-layout` moves the repo to the AI-NOC layout (uncommitted). Index holds the layout change; working tree adds `ruff format` on top, for two commits.

## Active State
- `src/rapp_tester/`, `test/`, `scripts/`, `deploy/{chart,rapp-package}/`, `pyproject.toml`, `uv.lock`, `Containerfile`, `.env.example`.
- Removed: `requirments.txt`, `migrate_db.sql`; untracked `.env`, `logs/` (local copies kept).
- Verified: `make check` (13 tests), `make csar` (19 files), podman build and run (`/health`, `/tests/load` = 12, uid 1000).

## Known Blockers
- Public GitHub repo tracks `.env` and `chart/values.yaml` with InfluxDB token and SSH password (in history since 13afb20).
- No auth on any route.
- `capture_radio_log` shells out to `ssh` without port 24 or the password; it fails even with the import fixed.

- GitHub token `ghp_...` in `test_case_examples.sh` and 12 `test_cases/*.yaml` (since a256827); tokens inside `artifactRepoUrl` also break URL injection in `deploy_via_nfo`.
- `collect_test_runs` waits for sideload monitors before iperf; metrics miss the traffic window.
- `compute_averages` reads `monitoring.cpu_thread.threads` instead of `.data.threads`; CPU averages always empty.
- `/tests/create`, `/tests/validate`, `/sideload/check`, `/dme/*` are not in the SME file, so Kong does not route them.
- `test_orchestrator_rapp.py:114` redefines `ValidationError`, so jsonschema errors escape the `except` and return 500 (only when jsonschema is installed; it is not in requirments.txt, so the image skips the schema check).

- Container does not exit on SIGTERM (Python as PID 1, Flask dev server); pod stop waits the grace period.
- `jsonschema` and `influxdb-client` are not runtime dependencies; schema check is skipped, influx optional extra.

## Next Steps
1. Rotate InfluxDB token and SSH password; untrack `.env`; move chart secrets to a Secret.
2. Commit and merge `fix/schema-sideload-debug` with `--no-ff` once approved.
3. Align `test_orchestrator_rapp.py` with `/tests/run` (Bearer header, response shape, timeout) and remove `/teiv/odus` calls or add the route.

## Chronological History
- 2026-12-31: restructured to src/ layout with uv, ruff, pytest, Containerfile, deploy/.
- 2026-12-31: README split into docs/; every route, Make target and file reference checked against the code.
- 2026-12-31: schema in `init_db` with ALTER for old DBs; `/sideload/check` returns JSON; `FLASK_DEBUG` gates debug.
- 2026-12-31: reviewed repo; reproduced schema failures in a scratch DB.
