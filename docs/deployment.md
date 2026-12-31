# Deployment

The rApp runs as one pod in namespace `nonrtric`. The rApp Manager deploys it from a CSAR package: ACM installs the Helm chart and SME registers the APIs with Kong. For development, the chart can also be installed with Helm directly, or the app run on a workstation.

Addresses used below are in [lab-environment.md](lab-environment.md).

## Configuration

The app reads these environment variables. `deploy/chart/values.yaml` passes them to the pod.

| Variable | Used by | Purpose |
|---|---|---|
| `NFO_BASE_URL` | `app.py`, validator | O2 DMS base URL, e.g. `http://<nfo>:8080/api/o2dms/v2` |
| `RAPP_URL` | `app.py` | URL the app uses to call its own `/ue/*` routes during a test |
| `ADB_MACHINE_SSH_HOST`, `ADB_MACHINE_SSH_USER`, `ADB_MACHINE_SSH_PASSWORD` | `ue_client.py` | SSH login to the machine that has the phone on adb |
| `INFLUXDB_URL`, `INFLUXDB_TOKEN`, `INFLUXDB_ORG`, `INFLUXDB_BUCKET` | `influx_writer.py` | Not used at the moment: `app.py` does not import `influx_writer` |
| `APP_ID`, `SME_DISCOVERY_ENDPOINT` | chart only | Injected by ACM; the app does not read them |
| `RAPP_NAME`, `RAPP_VERSION` | `/dme/info` | Optional, default `rapp-gnb-test`, `1.0.0` |
| `FLASK_DEBUG` | `app.py` | `1` turns on the Werkzeug debugger. Leave unset outside a workstation |

Keep secrets out of git: put them in `.env` locally and in a Kubernetes Secret for the cluster.

## Run on a workstation

Needs [uv](https://docs.astral.sh/uv/). It installs Python 3.12 if missing.

```bash
make sync                          # .venv from uv.lock
cp .env.example .env               # then fill it in
set -a; . ./.env; set +a
make run                           # rapp-tester, listens on 0.0.0.0:5000
curl http://localhost:5000/health
```

Dependencies are in `pyproject.toml` and pinned in `uv.lock`. Add one with `uv add <pkg>`; the image build uses the lock as is.

The app creates `rapp.db` (SQLite) and `test_results/` in the working directory.

## Build and publish

```bash
make build TAG=2.0.0               # Containerfile; podman if present, else docker
make push TAG=2.0.0                # to bmw.ece.ntust.edu.tw/infidel/rapp-gnb-test
helm package deploy/chart           # rapp-gnb-test-1.0.0.tgz
curl -F "chart=@rapp-gnb-test-1.0.0.tgz" http://192.168.8.69:32344/api/charts
```

`TAG` defaults to `latest`; `deploy/chart/values.yaml` pins `2.0.0`. ACM pulls the chart from ChartMuseum, so upload it before PRIME.

## Deploy through the rApp Manager

The `Makefile` holds the whole lifecycle. `RAPPMGR` defaults to `http://192.168.8.69:30096`.

```bash
make upload         # zip deploy/rapp-package/ into rapp-gnb-test.csar, delete the old rApp, upload
make prime          # registers the ACM composition
make instantiate    # instance 00000000-0000-0000-0000-000000000001
make deploy         # ACM installs the chart, SME registers APIs in Kong
```

Check progress:

```bash
make list
curl -s "$RAPPMGR/rapps/rapp-gnb-test" | jq '{state, compositionId}'          # PRIMED after make prime
curl -s "$RAPPMGR/rapps/rapp-gnb-test/instance/00000000-0000-0000-0000-000000000001" \
  | jq '{state, reason, acm, sme}'                                            # DEPLOYED after make deploy
kubectl -n nonrtric get pods -l app=rapp-gnb-test
```

Each target is one call to the rApp Manager:

| Target | Request |
|---|---|
| `upload` | `DELETE /rapps/rapp-gnb-test`, then `POST /rapps/rapp-gnb-test` with the CSAR as `file` |
| `prime` | `PUT /rapps/rapp-gnb-test` `{"primeOrder":"PRIME"}` |
| `instantiate` | `POST /rapps/rapp-gnb-test/instance` with `acm.instance=instance` and SME `provider-function-1`, `api-set-1`, `invoker-app1` |
| `deploy` | `PUT /rapps/rapp-gnb-test/instance/<id>` `{"deployOrder":"DEPLOY"}` |

The CSAR content is in `deploy/rapp-package/`: `Definitions/` (ASD), `Files/Acm/` (composition and instance), `Files/Sme/` (provider, service APIs, invoker).

### Teardown

The rApp Manager accepts each step only from the state the previous step leaves:

```bash
make undeploy          # DEPLOYED -> UNDEPLOYED
make delete-instance
make deprime           # needs no instances left
make delete-rapp
```

### The csar-* targets

The `Makefile` has a second, older set of targets (`csar-build`, `csar-deploy`, `csar-prime`, `csar-instance`, `csar-activate`, ...). They differ from the targets above:

- `csar-build` also builds and pushes the image and packs the chart into `deploy/rapp-package/Artifacts/`.
- `csar-deploy` uploads to `/rapps/commission`.
- `csar-instance` uses ACM instance `gnb-test-k8s-instance` and no SME invoker, and lets the rApp Manager pick the instance ID; pass it on as `INSTANCE_ID=...`.

Use one set, not both.

## Access the API

| Path | Base URL |
|---|---|
| Kong (SME) | `$KONG_BASE`, e.g. `$KONG_BASE/tests/1.0.0/list`; only the 22 routes in `deploy/rapp-package/Files/Sme/serviceapis/api-set-1.json` |
| Port-forward | `kubectl -n nonrtric port-forward svc/rapp-gnb-test 5000:5000`, then `http://localhost:5000` |
| In cluster | `http://rapp-gnb-test.nonrtric:5000` |

The app serves every route both as `/<group>/<path>` and `/<group>/<version>/<path>`; see [api.md](api.md).

## Install with Helm only

Skips the rApp Manager, ACM and SME. Kong has no routes in this case.

```bash
make chart-install NAMESPACE=nonrtric TAG=2.0.0
kubectl -n nonrtric port-forward svc/rapp-gnb-test 5000:5000
make chart-uninstall NAMESPACE=nonrtric
```

The chart claims a 10 Gi PVC for `/app/test_results`. The SQLite file `rapp.db` is in `/app`, outside the PVC, so the test registry and results tables are lost when the pod restarts; the JSON files stay.
