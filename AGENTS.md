# AGENTS.md

## Overview
Flask rApp that deploys gNB network functions through an O2 DMS (NFO) API, drives an Android UE over SSH and adb, collects iperf and sideload host metrics, and stores results in SQLite and JSON files.

## Toolchain
- Python 3.9 (Dockerfile base `python:3.9-slim`), dependencies in `requirments.txt` (file name is misspelled)
- Flask, requests, paramiko, numpy, PyYAML, kubernetes client
- Helm chart in `chart/`, CSAR package in `rapp-package/`, rApp Manager targets in `Makefile`
- No test suite, no linter config

## Commands
- Syntax check: `python3 -m py_compile *.py`
- Lint: `uvx pyflakes *.py`
- Run: `source .env && python app.py` (port 5000)
- Build CSAR: `make csar`
- rApp Manager lifecycle: `make upload prime instantiate deploy`

## Docs
- `Readme.md` is the overview; topic docs live in `docs/` (deployment, api, test-cases, ue-control, sideload, troubleshooting, lab-environment, r1-validation).
- Lab IPs and IDs belong in `docs/lab-environment.md` only; other docs use the shell variables defined there.
- `docs/api.md` must list every route in `app.py`; Kong column follows `rapp-package/Files/Sme/serviceapis/api-set-1.json`.
