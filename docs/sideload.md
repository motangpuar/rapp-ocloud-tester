# Sideload Integration

A sideload is a profiling agent that runs on an O-Cloud worker node (separate project). It registers with the rApp through Kong. During a test the rApp calls the agent's monitoring APIs directly at the registered IP, bypassing Kong.

```
sideload agent (node inoue)
   |  POST /sideload/1.0.0/register        via Kong ($KONG_BASE)
   v
rApp  -- stores node, IP, port, RT config in SQLite, returns instance_id
   |  POST http://<ip>:<port>/<metric>/monitor   direct, during each test run
   v
sideload agent
```

## Registration

Point the agent at Kong and start it; it calls `/sideload/1.0.0/register` in a loop:

```bash
export RAPP_URL="$KONG_BASE"     # see lab-environment.md
export NODE_NAME=inoue
export SVC_PORT=8080
python app.py                    # in the sideload project
```

Request:

```json
{
  "node_name": "inoue",
  "ip_addresses": ["192.168.8.60", "10.244.1.5"],
  "port": 8080,
  "rt_config": {"isolated_cpus": "8-15", "tuned_profile": "cpu-partitioning"}
}
```

The rApp calls `http://<ip>:<port>/health` for each address with a 3 s timeout and keeps the first that answers 200. With none, it returns 400 `{"error": "no reachable IPs"}`.

Response:

```json
{
  "registered": true,
  "instance_id": "e2d5b9c9-b805-4492-a702-85fec46e20be",
  "node_name": "inoue",
  "validated_ip": "192.168.8.60",
  "all_ips": [{"ip": "192.168.8.60", "reachable": true}, {"ip": "10.244.1.5", "reachable": false}],
  "endpoint": "http://192.168.8.60:8080"
}
```

A second registration with the same `node_name` updates IP and port and returns the first `instance_id`, so test cases can keep referring to it.

`rt_config` keys stored in `sideload_rt_reports`: `isolated_cpus`, `online_cpus`, `tuned_profile`, `rt_throttling_us`, `rt_period_us`, `kernel_version`, `cpu_governor`, `hugepages_total`, `hugepages_free`, `hugepagesize`.

Check:

```bash
curl -s "$KONG_BASE/sideload/1.0.0/list" | jq
curl -s "$KONG_BASE/sideload/1.0.0/report/<instance_id>" | jq   # fetches /report from the agent now
kubectl -n nonrtric port-forward svc/rapp-gnb-test 5000:5000 &
curl -s http://localhost:5000/sideload/check | jq                # health of every agent; not routed by Kong
```

## Use in a test case

Set `target.sideloadInstanceId` to the `instance_id`, and `target.ptpInterface` to monitor PTP. Format: [test-cases.md](test-cases.md).

## Calls during a run

Before each run's iperf, the rApp starts these requests in parallel, with `duration = iperfDuration + 2` and HTTP timeout `duration + 10`:

| Metric | Request | Body |
|---|---|---|
| cpu_thread | `POST /perf/thread_cpu_monitor` | `{"duration": d, "pgrep": "softmodem"}` |
| cpu_core | `POST /cpu/monitor` | `{"duration": d}` |
| memory | `POST /memory/monitor` | `{"duration": d}` |
| disk | `POST /disk/monitor` | `{"device": "sda", "duration": d}` |
| hugepages | `POST /hugepages/monitor` | `{"duration": d}` |
| power | `POST /power/monitor` | `{"duration": d}` |
| network | `POST /network/monitor` | `{"duration": d, "interfaces": ["all"]}` |
| ptp | `POST /ptp/monitor` | `{"duration": d, "interface": "<ptpInterface>", "include_timeseries": true}` |

It also reads `GET /report` once per permutation for the RT config.

The rApp waits for all eight to return before it starts iperf. The metrics therefore cover the seconds before the traffic, not the traffic itself.

`compute_averages` is meant to turn `cpu_thread` results into `avg_cpu_percent` and `cpu_breakdown` (sum of `threads[].avg_cpu` per thread name). It looks for `threads` one level too high (`monitoring.cpu_thread` instead of `monitoring.cpu_thread.data`), so both stay empty at the moment.

Sample responses from the agent:

```json
// /memory/monitor
{"duration": 3, "samples": 3, "unit": "kB",
 "memory": {"total": {"avg": 131599460.0, "min": 131599460, "max": 131599460},
            "used_percent": {"avg": 35.07, "min": 35.07, "max": 35.07}}}

// /disk/monitor
{"device": "sda", "duration": 3, "samples": 3,
 "io": {"write_iops": {"avg": 26.33, "min": 0, "max": 61}, "write_kb": {"avg": 265.83, "min": 0.0, "max": 601.5}}}

// /hugepages/monitor
{"duration": 2, "samples": 2,
 "hugepages": {"size_1048576kB": {"total": {"avg": 32.0}, "free": {"avg": 32.0}, "used_percent": {"avg": 0.0}}}}
```

## Stored files

```
test_results/
├── exec_<exec_id>_<testId>_<param_suffix>_<unix>.json
└── sideload_dumps/<testId>/<param_suffix>/<exec_id>/
    ├── run_0_cpu_thread.json
    ├── run_0_cpu_core.json
    ├── run_0_memory.json
    ├── run_0_disk.json
    ├── run_0_hugepages.json
    ├── run_0_power.json
    ├── run_0_network.json
    └── run_0_ptp.json
```

The execution file:

```json
{
  "test_id": "...", "execution_id": 400, "parameters": {...}, "status": "completed",
  "deployments": [{"nf_name": "oai-du-fhi-72", "deployment": {"instance_id": "...", ...}}],
  "timestamp": "...", "execution_time": 412.3,
  "raw_data": {
    "sideload_url": "http://192.168.8.60:8080",
    "sideload_metadata": {"instance_id": "...", "ip_address": "192.168.8.60", "port": 8080, "rt_config": {...}},
    "runs": [{"run_id": 0, "ue_status": {...}, "iperf": {...}, "monitoring": {...},
              "monitoring_summary": {"total_metrics": 8, "successful": 8, "failed": 0}}],
    "total_runs": 1, "successful_runs": 1
  }
}
```

`sideload_metadata.node_name` is always `null`: the lookup reads only IP and port.

Problems with registration and metrics: [troubleshooting.md](troubleshooting.md#sideload).
