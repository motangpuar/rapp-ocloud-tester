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
