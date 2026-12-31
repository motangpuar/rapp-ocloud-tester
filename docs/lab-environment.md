# Lab Environment

Addresses and IDs of the lab setup that the other docs and the defaults in the code use. Change these when the lab changes; the other docs refer to them by variable name.

Credentials are not listed here. They come from environment variables (see [deployment.md](deployment.md#configuration)).

## Shell variables used in the docs

```bash
export KUBECONFIG=/root/l-smo.config
export RAPPMGR=http://192.168.8.69:30096
export ACM=http://192.168.8.69:30969
export KONG_ADMIN=http://192.168.8.69:32081
export KONG_BASE="http://192.168.8.69:32080/gnb-test-api/port-5000-hash-5a42e08c-1f7e-5235-b97d-30d85c44275e"
export RAPP=http://localhost:5000        # after kubectl port-forward
```

`KONG_BASE` contains a hash that the Service Manager generates at SME registration. It changes when the rApp is registered again; read the current path from `$KONG_ADMIN/routes` (see [troubleshooting.md](troubleshooting.md#sme-and-kong)).

## SMO and Non-RT RIC

| Component | Address | Notes |
|---|---|---|
| rApp Manager | `192.168.8.69:30096` | NodePort; health at `/actuator/health` |
| ACM runtime | `192.168.8.69:30969` | Service `policy-clamp-runtime-acm-ext` in namespace `onap` |
| Kong proxy | `192.168.8.69:32080` | rApp APIs under `/gnb-test-api/...` |
| Kong admin | `192.168.8.69:32081` | `/services`, `/routes` |
| ChartMuseum | `192.168.8.69:32344` | In cluster: `chartmuseum.chartmuseum:8080` |
| rApp namespace | `nonrtric` | Service `rapp-gnb-test:5000` |
| Kubeconfig | `/root/l-smo.config` | On the SMO host |

## O-Cloud and test targets

| Item | Value |
|---|---|
| NFO (O2 DMS) | `http://192.168.8.35:8080/api/o2dms/v2` |
| Target cluster ID | `cc1397ba-b1c4-4a3e-bc8d-6af58ef53818` |
| Radio nodes | `joule`, `kepler` |
| O-RU vendors | LiteON, Pegatron |
| Sideload node | `inoue`, `192.168.8.60:8080` |
| AMF | `192.168.8.103` |
| Helm templates | `github.com/motangpuar/ocloud-helm-templates`, branches `starlingx/liteon`, `starlingx/pegatron` |
| gNB image | `oaisoftwarealliance/oai-gnb-fhi72:2026.w04` |
| InfluxDB | `http://192.168.8.69:30138`, bucket `cicd-test-results` |
| Image registry | `bmw.ece.ntust.edu.tw/infidel` |

## UE

| Item | Value | Set in |
|---|---|---|
| ADB host | `140.118.162.81`, SSH port 24 | `ADB_MACHINE_SSH_HOST`; port is fixed in `ue_client.py` |
| Phone | Samsung SM-G9860, Android 11, serial `R5CN30TMBYR` | serial fixed in `ue_client.py` |
| Data interface | `rmnet_data0`, UE IP in `10.45.0.0/16` | `ue_client.py` |
| iperf3 server | `10.45.100.1` | `app.py`, `ue_client.py` |
| iperf3 binary on phone | `/data/local/tmp/iperf3` | `ue_client.py` |
