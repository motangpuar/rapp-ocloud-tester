# rapp-ocloud-tester

An O-RAN rApp that runs automated gNB tests on an O-Cloud. For each test case it deploys the gNB network functions through the O2 DMS (NFO), attaches a real 5G phone, measures throughput and radio quality with iperf3, collects host metrics from a sideload agent on the radio node, and tears the deployment down again. It repeats this for every combination of the parameters in the test case, such as isolated CPUs or iperf bitrate.

The rApp Manager deploys it in the Non-RT RIC (ACM for the Helm chart, SME for the Kong routes).

```
rApp Manager   --[ACM: install Helm chart]-------------->  rApp pod
rApp Manager   --[SME: register 22 API routes]---------->  Kong gateway
Kong gateway   --[HTTP: client and sideload calls]------>  rApp pod
rApp pod       --[O2 DMS: deploy, terminate]------------>  NFO
NFO            --[Helm: gNB network functions]---------->  O-Cloud cluster
rApp pod       --[SSH + adb: status, airplane, iperf3]-->  Android UE
iperf3 server  --[UDP downlink, 10.45.100.1]------------>  Android UE
rApp pod       --[HTTP: monitor APIs]------------------->  sideload agent
```
Each line is one connection: source, protocol and purpose, target.

## Components

| Path | Role |
|---|---|
| `src/rapp_tester/app.py` | Flask API, test runner, result files; entry point `rapp-tester` |
| `src/rapp_tester/db.py` | SQLite schema and queries (`rapp.db`) |
| `src/rapp_tester/ue_client.py` | Phone control over SSH and adb |
| `src/rapp_tester/orchestrator.py` | Test case validation (schema, NFO cluster, GitHub branch) and a CLI client |
| `src/rapp_tester/{influx_writer,teiv_client,sideload_client}.py` | Not imported by `app.py` at the moment |
| `test/` | pytest suite; needs no lab hardware |
| `test_cases/` | Test case YAML files; the API reads and writes this directory |
| `scripts/` | `test_case_examples.sh`, curl calls against a running rApp |
| `deploy/chart/` | Helm chart |
| `deploy/rapp-package/` | CSAR content: ASD, ACM composition and instance, SME definitions |
| `Containerfile` | Image build with uv, Python 3.12 |

## Quick start

On a workstation:

```bash
make sync                          # uv sync: .venv with runtime and dev dependencies
cp .env.example .env               # fill in NFO_BASE_URL, RAPP_URL, ADB_MACHINE_SSH_*
set -a; . ./.env; set +a
make run                           # rapp-tester on :5000
curl http://localhost:5000/health
make check                         # ruff and pytest
```

On the cluster, through the rApp Manager:

```bash
make upload && make prime && make instantiate && make deploy
kubectl -n nonrtric get pods -l app=rapp-gnb-test
```

Run a test:

```bash
curl -X POST http://localhost:5000/tests/load
curl -X POST http://localhost:5000/tests/run/f1-liteon-joule-cpu-bandwidth \
  -H "Authorization: Bearer $GITHUB_TOKEN"
curl http://localhost:5000/tests/results | jq
```

## Documentation

| Doc | Content |
|---|---|
| [docs/deployment.md](docs/deployment.md) | Configuration, build, rApp Manager lifecycle, Helm-only install |
| [docs/api.md](docs/api.md) | Every route, with Kong availability and auth |
| [docs/test-cases.md](docs/test-cases.md) | Test case format, parameter sweep, run sequence, validation |
| [docs/ue-control.md](docs/ue-control.md) | Phone setup, status fields, iperf, airplane mode |
| [docs/sideload.md](docs/sideload.md) | Sideload registration, metrics collected, stored files |
| [docs/troubleshooting.md](docs/troubleshooting.md) | ACM, SME/Kong, pod, network, UE and sideload problems |
| [docs/lab-environment.md](docs/lab-environment.md) | Addresses, IDs and devices of the lab setup |
| [docs/r1-validation.md](docs/r1-validation.md) | R1 interface validation report, 2026-02-03 |

## Known limits

- No route checks who calls it.
- `/tests/run` holds the HTTP request open until all permutations finish, which can take hours.
- One phone, with its serial fixed in `ue_client.py`. Concurrent UE requests share one SSH connection.
- Sideload metrics are collected before iperf starts, not during it, and CPU averages are not computed. See [docs/sideload.md](docs/sideload.md#calls-during-a-run).
- `rapp.db` is outside the chart's PVC, so the test registry resets when the pod restarts.
- Tests cover the database and the pure helpers in `app.py`, not the NFO, UE or sideload paths.
