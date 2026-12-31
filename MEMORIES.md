# MEMORIES.md

## Current Status
- 2026-12-31: branch `fix/schema-sideload-debug` fixes schema, `/sideload/check`, `subprocess` import, debug flag (uncommitted).

## Active State
- Modified: `db.py`, `migrate_db.sql`, `app.py`, `ue_client.py`; new `AGENTS.md`, `MEMORIES.md`. All uncommitted.

## Known Blockers
- Public GitHub repo tracks `.env` and `chart/values.yaml` with InfluxDB token and SSH password (in history since 13afb20).
- No auth on any route.
- `capture_radio_log` shells out to `ssh` without port 24 or the password; it fails even with the import fixed.

## Next Steps
1. Rotate InfluxDB token and SSH password; untrack `.env`; move chart secrets to a Secret.
2. Commit and merge `fix/schema-sideload-debug` with `--no-ff` once approved.
3. Align `test_orchestrator_rapp.py` with `/tests/run` (Bearer header, response shape, timeout) and remove `/teiv/odus` calls or add the route.

## Chronological History
- 2026-12-31: schema in `init_db` with ALTER for old DBs; `/sideload/check` returns JSON; `FLASK_DEBUG` gates debug.
- 2026-12-31: reviewed repo; reproduced schema failures in a scratch DB.
