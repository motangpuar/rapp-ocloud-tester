# API Reference

All routes are in `src/rapp_tester/app.py`. Request and response bodies are JSON.

## Paths and versions

Every route except `/health` and `/dme/*` has two forms: `/<group>/<path>` and `/<group>/<version>/<path>`. Any string works as `<version>`; the docs use `1.0.0`, which is the form Kong routes.

```bash
curl http://localhost:5000/tests/list
curl http://localhost:5000/tests/1.0.0/list      # same handler
```

The column Kong says whether the route is in `deploy/rapp-package/Files/Sme/serviceapis/api-set-1.json`. Routes marked no are reachable by port-forward or in-cluster only.

## Authentication

No route checks who calls it. `/tests/run` needs `Authorization: Bearer <github_token>`: the token goes into each NF's repo URL so the NFO can clone private Helm charts. `/tests/create` and `/tests/validate` use the same header, if sent, to check branches on GitHub.

## Health

| Method | Path | Kong | Response |
|---|---|---|---|
| GET | `/health` | yes | `{"status":"healthy"}` |
| GET | `/dme/health` | no | `{"status":"ok"}` |
| GET | `/dme/info` | no | name, version, endpoint list |

## Tests

| Method | Path | Kong | Purpose |
|---|---|---|---|
| POST | `/tests/validate` | no | Check a test case; 200 if `status` is `VALID`, else 400 |
| POST | `/tests/create` | no | Validate, write `test_cases/<testId>.yaml`, register it. 201, 400 on validation failure, 409 if the file exists |
| POST | `/tests/load` | yes | Register every `*.yaml` under `test_cases/`. No body |
| GET | `/tests/list` | yes | `{"tests":[{testId, testType, targetOdu}]}` |
| POST | `/tests/run/<test_id>` | yes | Run all parameter permutations. Needs Bearer token; 401 without, 404 if unknown |
| GET | `/tests/results?limit=50` | yes | Latest executions with averages, from SQLite |

The test case format and the run sequence are in [test-cases.md](test-cases.md).

`/tests/run` answers only after the last permutation finishes. One permutation takes at least `stabilizationTime + runsPerCase * (iperfDuration + 10) + 33` seconds plus deployment time, so set a long client timeout. Response:

```json
{
  "status": "OK",
  "summary": {
    "test_id": "f1-liteon-joule-cpu-bandwidth",
    "timestamp": "...",
    "total_permutations": 6,
    "permutations": [
      {"parameters": {"iperf_bandwidth_mbps": 100, "wr_isolcpus": 8},
       "status": "completed", "execution_id": 12, "execution_time": 412.3,
       "results_file": "test_results/exec_12_...json", "error": null}
    ]
  }
}
```

`status` per permutation is `completed` (at least one run succeeded), `failed` (no run succeeded) or `deployment_failed`.

## Results

| Method | Path | Kong | Purpose |
|---|---|---|---|
| GET | `/results/list` | yes | Files `test_results/exec_*.json` with size and time |
| GET | `/results/export/<execution_id>` | yes | Raw result file of one execution |
| GET | `/results/analyze/<exec_id>` | yes | Per-run breakdown. Returns an empty `permutations` list at the moment: it reads a key the result files do not contain |
| GET | `/plot/throughput/<exec_id>` | yes | Throughput, jitter and loss per run |
| GET | `/plot/cpu/<test_id>/<param_suffix>/<exec_id>/<run_id>` | yes | Per-core CPU timeseries from the sideload dump |
| GET | `/plot/memory/<test_id>/<param_suffix>/<exec_id>/<run_id>` | yes | Memory dump, as stored |
| GET | `/plot/power/<test_id>/<param_suffix>/<exec_id>/<run_id>` | yes | Power dump, as stored |

`param_suffix` is the parameter set as `key_value` pairs joined by `_`, keys sorted: `iperf_bandwidth_mbps_100_wr_isolcpus_8`.

## UE

The app reaches the phone over SSH and adb; see [ue-control.md](ue-control.md).

| Method | Path | Kong | Body | Purpose |
|---|---|---|---|---|
| GET | `/ue/status` | yes | | Attach state, IP, signal, cell, device |
| POST | `/ue/iperf` | yes | `{"bitrate": 10, "duration": 20}` | UDP downlink iperf3 to `10.45.100.1`; bitrate in Mbit/s, duration in s. Returns raw iperf3 JSON |
| POST | `/ue/airplane/on` | yes | | |
| POST | `/ue/airplane/off` | yes | | |
| POST | `/ue/airplane/toggle` | yes | | |

## NFO

| Method | Path | Kong | Purpose |
|---|---|---|---|
| POST | `/nfo/deploy` | yes | Create descriptor, deployment and instantiation in one call |
| GET | `/nfo/status/<instance_id>` | yes | Pass-through of the NFO deployment record |

`/nfo/deploy` body:

| Field | Required | Default |
|---|---|---|
| `name`, `profile_type`, `artifact_repo_url`, `artifact_name`, `target_cluster` | yes | |
| `description` | no | `""` |
| `artifact_repo_branch` | no | `main` |
| `values` | no | `{}` (Helm values) |
| `instantiation_params` | no | `{"namespace": "oai-test"}` |

```bash
curl -X POST http://localhost:5000/nfo/deploy -H 'Content-Type: application/json' -d '{
  "name": "oai-gnb-test",
  "profile_type": "kubernetes",
  "artifact_repo_url": "https://github.com/motangpuar/ocloud-helm-templates.git",
  "artifact_name": "oai-gnb-fhi-72",
  "artifact_repo_branch": "starlingx/pegatron",
  "target_cluster": "cc1397ba-b1c4-4a3e-bc8d-6af58ef53818"
}'
# {"descriptor_id": "...", "instance_id": "...", "operation_id": "...", "state": "COMPLETED"}
```

This route does not add a GitHub token, so it works for public chart repos only.

## Sideload

| Method | Path | Kong | Purpose |
|---|---|---|---|
| POST | `/sideload/register` | yes | Register a sideload agent; see [sideload.md](sideload.md) |
| GET | `/sideload/list` | yes | Active sideloads |
| GET | `/sideload/check` | no | Call `/health` on each active sideload |
| GET | `/sideload/report/<instance_id>` | yes | Fetch and store the agent's current RT config |
