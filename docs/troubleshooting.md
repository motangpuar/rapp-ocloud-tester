# Troubleshooting

Variables (`RAPPMGR`, `ACM`, `KONG_ADMIN`, `KONG_BASE`) are set in [lab-environment.md](lab-environment.md). `INST` below is the rApp instance ID, `00000000-0000-0000-0000-000000000001` with the default Make targets.

## rApp Manager and ACM

### PRIME fails

```bash
curl -s "$ACM/onap/policy/clamp/acm/v2/compositions" | jq     # ACM reachable?
kubectl get svc -n onap policy-clamp-runtime-acm-ext           # ACM runs in onap, not nonrtric
kubectl -n nonrtric logs rappmanager-0 --tail=50
```

Causes seen: ACM not reachable from the rApp Manager, invalid TOSCA in `deploy/rapp-package/Files/Acm/definition/compositions.json`, ACM Kubernetes participant down.

### DEPLOY fails or stays in DEPLOYING

```bash
curl -s "$RAPPMGR/rapps/rapp-gnb-test/instance/$INST" | jq '{state, reason, acm, sme}'

COMP=$(curl -s "$RAPPMGR/rapps/rapp-gnb-test" | jq -r .compositionId)
ACMI=$(curl -s "$RAPPMGR/rapps/rapp-gnb-test/instance/$INST" | jq -r .acm.acmInstanceId)
curl -s "$ACM/onap/policy/clamp/acm/v2/compositions/$COMP" | jq
curl -s "$ACM/onap/policy/clamp/acm/v2/compositions/$COMP/instances/$ACMI" | jq

kubectl get pods -n onap | grep 'clamp.*k8s'                   # Helm participant
curl -s http://192.168.8.69:32344/api/charts/rapp-gnb-test | jq  # chart in ChartMuseum?
helm list -A | grep rapp-gnb-test
kubectl -n nonrtric get pods -l app=rapp-gnb-test
kubectl -n nonrtric describe pod -l app=rapp-gnb-test
```

Causes seen:

- Chart not in ChartMuseum. Upload it, see [deployment.md](deployment.md#build-and-publish).
- Namespace `nonrtric` missing.
- Image pull errors: registry not reachable from the node, or wrong tag.
- `reason: "Unable to deploy SME"` with no pod: ACM created its instance but the Helm release did not finish. SME conflicts left by earlier attempts produce the same state while the pod still serves requests; check the pod before assuming a failure.

### Instance cannot be removed

An instance stuck in DEPLOYING cannot be undeployed (needs DEPLOYED), deleted (needs UNDEPLOYED) or deprimed (rApp still has an instance). Restart the rApp Manager:

```bash
make restart-manager                      # rollout restart deploy/rappmanager in nonrtric
kubectl -n nonrtric delete pod rappmanager-0   # if it runs as a StatefulSet pod instead
```

Check which one exists first: `kubectl -n nonrtric get deploy,sts,pod | grep rappmanager`. If the state survives the restart, an admin has to clean the rApp Manager database.

To bypass the rApp Manager, install with Helm only ([deployment.md](deployment.md#install-with-helm-only)).

## SME and Kong

```bash
kubectl -n nonrtric get pods | grep -E 'servicemanager|kong'
curl -s "$KONG_ADMIN/services" | jq '.data[] | select(.name | contains("gnb-test-api")) | {name, host, port, path}'
curl -s "$KONG_ADMIN/routes"   | jq '.data[] | select(.name | contains("gnb-test-api")) | {name, paths}'
```

- No routes: SME registration failed. The list should hold 22 routes, one per URI in `deploy/rapp-package/Files/Sme/serviceapis/api-set-1.json`.
- `{"message": "no Route matched with those values"}`: the path is not registered. Use the versioned form (`/tests/1.0.0/list`), and check that the route is in the SME file; `/tests/create`, `/tests/validate`, `/sideload/check` and `/dme/*` are not.
- 404 from the app through Kong: an old image without versioned routes. Check `kubectl -n nonrtric get pod -l app=rapp-gnb-test -o jsonpath='{.items[0].spec.containers[0].image}'`.
- `KONG_BASE` stopped working after a redeploy: the hash in the path changed. Read it again from `/routes`.

## rApp pod

```bash
kubectl -n nonrtric logs -l app=rapp-gnb-test --tail=100
kubectl -n nonrtric get events --sort-by=.lastTimestamp | grep rapp-gnb-test
kubectl -n nonrtric rollout restart deployment rapp-gnb-test
```

- `no such table` or missing-column errors: the image predates the schema fix. `init_db()` runs at start-up and creates or upgrades the tables; restart the pod.
- Test list empty after a restart: `rapp.db` is outside the PVC. Run `POST /tests/load` again.
- `/tests/run` returns 401: send `Authorization: Bearer <github_token>`.
- `/tests/run` client times out: the request stays open until every permutation finishes ([api.md](api.md#tests)). The run goes on in the pod; read results from `/tests/results`.

## Network from the pod

```bash
kubectl -n nonrtric exec deploy/rapp-gnb-test -- python -c \
  "import requests,os; print(requests.get(os.environ['NFO_BASE_URL'] + '/deployments/', timeout=5).status_code)"
kubectl run -it --rm curl --image=curlimages/curl --restart=Never -- \
  curl -v http://rapp-gnb-test.nonrtric:5000/health
```

The image has no `curl`; use Python inside the rApp pod.

## UE

- Every `/ue/status` field is `null`: SSH to the adb machine failed. Check `ADB_MACHINE_SSH_*`, and that port 24 is open from the pod.
- `attached` false with airplane mode off: no PDU session on `rmnet_data0`, or the address is not in `10.45.0.0/16`.
- iperf returns `null`: iperf3 binary missing at `/data/local/tmp/iperf3`, or server `10.45.100.1` not reachable from the UE.
- Runs skipped with `[WARN] UE not attached`: the UE did not attach within 5 s after airplane mode off. Raise `stabilizationTime` or check the cell.

More in [ue-control.md](ue-control.md).

## Sideload

- `{"error": "no reachable IPs"}`: the rApp pod cannot reach `http://<ip>:<port>/health` on any listed address. Test with `curl http://<ip>:8080/health` from a pod, and check firewall rules for port 8080.
- Metrics `null`: the agent lacks host access. Run it privileged with `/proc` and `/sys` mounted from the host. Power needs RAPL; disk and network need existing device names.
- `raw_data.runs[].monitoring.<metric>.status` is `ERROR_...` or `FAIL_HTTP_...` in the execution file: the agent timed out or refused; see the pod log line `[ERROR] <metric> failed`.
