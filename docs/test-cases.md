# Test Cases

A test case is a YAML file in `test_cases/` (or a JSON body to `/tests/create`). It names the network functions to deploy, the parameters to sweep, and how many measurement runs to take. Examples: `test_cases/*.yaml` and `scripts/test_case_examples.sh`.

## Format

```yaml
testId: f1-liteon-joule-cpu-bandwidth      # [a-zA-Z0-9_-]+, also the file name
testType: BANDWIDTH_SCALING                # BANDWIDTH_SCALING | TIMING_WINDOWS | LATENCY | THROUGHPUT
description: "F1 split, LiteON O-RU, Joule"
target:
  oduUrn: urn:o-ran:gnb:joule-liteon       # stored as oru_vendor in results
  cellUrn: urn:o-ran:cell:joule-liteon
  cluster: cc1397ba-b1c4-4a3e-bc8d-6af58ef53818   # NFO cluster ID
  sideloadInstanceId: 139d2f51-...         # optional, from /sideload/register
  ptpInterface: ens1f0                     # optional, enables PTP monitoring
nf:                                        # deployed in this order
  - artifactName: oai-cu                   # chart path inside the repo
    artifactRepoUrl: https://github.com/motangpuar/ocloud-helm-templates.git
    branch: starlingx/liteon
    image: {repository: oaisoftwarealliance/oai-gnb-fhi72, version: 2026.w04}
    extra: {amfhost: 192.168.8.103}        # copied into Helm config
  - artifactName: oai-du-fhi-72
    artifactRepoUrl: https://github.com/motangpuar/ocloud-helm-templates.git
    branch: starlingx/liteon
    image: {repository: oaisoftwarealliance/oai-gnb-fhi72, version: 2026.w04}
    parameters:                            # lists are swept
      wr_isolcpus: [8, 14]
      iperf_bandwidth_mbps: [100, 400, 700]
    baseline: {wr_isolcpus: 10, memory: 16Gi, hugepages: 16Gi}
execution:
  runsPerCase: 1          # default 3
  stabilizationTime: 30   # seconds after deploy, default 30
  iperfDuration: 60       # seconds, default 10
```

Required: `testId`, `testType`, `description`, `target.oduUrn`, `target.cellUrn`, `target.cluster`, `execution`, and for each NF `artifactName`, `artifactRepoUrl`, `branch`, `image.repository`, `image.version`.

Put the plain GitHub URL in `artifactRepoUrl`. The app adds the token from the `Authorization` header at deploy time. A URL that already holds a token produces a broken URL after the app adds its own.

## Parameters

- The app merges `parameters` from all NFs and runs the Cartesian product. The example above gives 2 x 3 = 6 permutations. A key defined in two NFs keeps the last value and prints a warning.
- For each NF, a parameter key listed in that NF's `parameters` overrides the same key in `baseline` and is also written to Helm `config`. The baseline becomes `resources.limits.nf` and `resources.requests.nf`; the image becomes `nfimage.repository` and `nfimage.version`.
- `iperf_bandwidth_mbps` also sets the iperf bitrate (default 50 Mbit/s if absent). It is a Helm value too, like every other parameter.
- A value can be any YAML value, e.g. `T1a_cp_dl: [{min: 285, max: 429}, {min: 285, max: 470}]`.

## What a run does

For each permutation, `/tests/run` goes through these steps:

1. Deploys each NF through the NFO. If one fails, it terminates the NFs already deployed and moves to the next permutation.
2. Inserts a row in `test_executions` and waits `stabilizationTime`.
3. For each of `runsPerCase`:
   1. Turns airplane mode on, waits 2 s, turns it off, waits 5 s.
   2. Reads `/ue/status`; skips the run if the UE has no data IP.
   3. If a sideload is set, collects host metrics for `iperfDuration + 2` s (see [sideload.md](sideload.md)). This step finishes before iperf starts.
   4. Runs iperf3 UDP downlink for `iperfDuration`; skips the run if iperf returns nothing.
   5. Waits 3 s.
4. Stores averages (throughput, jitter, loss, RSRP, RSRQ, SINR, CPU) in `test_results`. A run with no signal reading counts as 0 in the signal averages.
5. Terminates all NFs, writes `test_results/exec_<id>_<testId>_<param_suffix>_<unix>.json`, waits 30 s.

## Create and validate

`/tests/validate` and `/tests/create` run the same checks:

| Check | What it does |
|---|---|
| `schema` | JSON schema; skipped when `jsonschema` is not installed |
| `required_fields` | Fields listed above |
| `cluster_health` | `POST {NFO_BASE_URL}/api/kubernetes-clusters/<cluster>/test_connection/` |
| `github_branches` | `git ls-remote` per NF, with the Bearer token if sent |

```bash
export RAPP=http://localhost:5000
export GITHUB_TOKEN=...        # needs read access to the chart repos

curl -s -X POST "$RAPP/tests/1.0.0/validate" \
  -H "Authorization: Bearer $GITHUB_TOKEN" -H 'Content-Type: application/json' \
  -d @my-test.json | jq '.status, .errors'

curl -s -X POST "$RAPP/tests/1.0.0/create" \
  -H "Authorization: Bearer $GITHUB_TOKEN" -H 'Content-Type: application/json' \
  -d @my-test.json | jq
```

Responses:

```json
// /tests/validate, 200 or 400
{"testId": "...", "status": "VALID", "checks": {"schema": {...}, "required_fields": {...},
 "cluster_health": {...}, "github_branches": {...}}, "errors": []}

// /tests/create, 201
{"status": "created", "testId": "...", "filepath": "test_cases/<id>.yaml", "message": "...", "validation": {...}}

// /tests/create, 400
{"status": "VALIDATION_FAILED", "testId": "...", "errors": ["Missing target field: 'cellUrn'", "..."], "checks": {...}}
```

`/tests/validate` reports a failure as `"status": "FAILED"`; `/tests/create` wraps it as `VALIDATION_FAILED`. Typical error strings:

- `Missing required field: 'execution' (Execution parameters)`
- `Cluster validation failed: Cluster <id> not found in NFO (404)`
- `NF[0] oai-cu: Branch '<branch>' not found in motangpuar/ocloud-helm-templates`

## Load and run

```bash
curl -s -X POST "$RAPP/tests/1.0.0/load" | jq            # registers every file in test_cases/
curl -s "$RAPP/tests/1.0.0/list" | jq '.tests[].testId'
curl -s -X POST --max-time 0 "$RAPP/tests/1.0.0/run/f1-liteon-joule-cpu-bandwidth" \
  -H "Authorization: Bearer $GITHUB_TOKEN" | jq '.summary.permutations[] | {parameters, status, execution_id}'
curl -s "$RAPP/tests/1.0.0/results?limit=10" | jq
```

Without the header, `/tests/run` returns 401 `{"error": "Missing Authorization header", ...}`.
