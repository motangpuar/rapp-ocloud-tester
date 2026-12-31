# AGENTS.md

## Overview
Flask rApp that deploys gNB network functions through an O2 DMS (NFO) API, drives an Android UE over SSH and adb, collects iperf and sideload host metrics, and stores results in SQLite and JSON files.

## Toolchain
- Python 3.12, uv, hatchling; package `rapp_tester` in `src/`, entry point `rapp-tester`
- Dependencies in `pyproject.toml`, pinned in `uv.lock`; add with `uv add`
- ruff (lint and format), pytest
- Image: `Containerfile` (uv multi-stage, uid 1000); Helm chart in `deploy/chart/`; CSAR content in `deploy/rapp-package/`
- Layout follows `~/Work/Techmeister/AI-NOC`: `src/<pkg>/`, `test/`, `scripts/`, `docs/`, `deploy/`, `.env.example`

## Commands
- Install: `make sync`
- Check: `make check` (ruff check, ruff format --check, pytest)
- Format: `make fmt`
- Run: `set -a; . ./.env; set +a; make run` (port 5000)
- Image: `make build TAG=<tag>`; push with `make push TAG=<tag>`
- CSAR: `make csar`; rApp Manager lifecycle: `make upload prime instantiate deploy`

## Layout rules
- Runtime data (`rapp.db`, `test_results/`, `logs/`) is written to the working directory and never committed.
- `test_cases/` is source: tracked, copied into the image, and written by `/tests/create`.
- `test/conftest.py` switches to a temp directory before collection because `app.py` creates files on import.
- Secrets live in `.env` (untracked); keep `.env.example` in step with the variables the code reads.

## Docs
- `README.md` is the overview; topic docs live in `docs/` (deployment, api, test-cases, ue-control, sideload, troubleshooting, lab-environment, r1-validation).
- Lab IPs and IDs belong in `docs/lab-environment.md` only; other docs use the shell variables defined there.
- `docs/api.md` must list every route in `src/rapp_tester/app.py`; Kong column follows `deploy/rapp-package/Files/Sme/serviceapis/api-set-1.json`.
- `docs/r1-validation.md` is a dated report; do not update its paths.
