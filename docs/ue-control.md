# UE Control

`ue_client.py` drives an Android phone through a separate machine: the app opens SSH to that machine (port 24) and runs `adb -s R5CN30TMBYR shell <cmd>`. Host, user and password come from `ADB_MACHINE_SSH_*`; port and serial are fixed in the code. Values are in [lab-environment.md](lab-environment.md#ue).

## Phone setup

- USB debugging on, phone authorised on the adb machine (`adb devices` lists it).
- iperf3 for Android at `/data/local/tmp/iperf3`, executable.
- An iperf3 server at `10.45.100.1` in the core network.
- The UE gets its PDU session on `rmnet_data0` with an address in `10.45.0.0/16`. `attached` is true only in that case.

## Status

```bash
curl -s http://localhost:5000/ue/status | jq
```

```json
{
  "attached": false,
  "data_ip": null,
  "airplane_mode": true,
  "nr_state": "NONE",
  "network_type": {"code": 0, "type": "Unknown"},
  "data_registration": {"code": 3, "state": "POWER_OFF"},
  "signal": null,
  "signal_level": null,
  "cell": {"pci": 103, "tac": 0, "arfcn": 432030, "mcc": "466", "mnc": "92",
           "nci": 8250720462, "operator_long": "Chunghwa", "operator_short": "Chunghwa"},
  "device": {"brand": "samsung", "manufacturer": "samsung", "model": "SM-G9860"},
  "android": {"version": "11", "sdk": "30"},
  "modem_baseband": "G9860ZCU3DUJB,G9860ZCU3DUJB"
}
```

| Field | Source on the phone |
|---|---|
| `attached`, `data_ip` | `ip addr show rmnet_data0` |
| `nr_state`, `network_type`, `data_registration`, `signal`, `signal_level`, `cell` | `dumpsys telephony.registry` |
| `airplane_mode` | `settings get global airplane_mode_on` |
| `device`, `android`, `modem_baseband` | `getprop` |

`signal` holds `rsrp`, `rsrq`, `sinr` from `CellSignalStrengthNr`; it is `null` when the phone reports no NR signal. Each field is a separate adb call, so one status request takes several seconds.

## iperf

```bash
curl -s -X POST http://localhost:5000/ue/iperf -H 'Content-Type: application/json' \
  -d '{"bitrate": 100, "duration": 20}' | jq '.end.sum.bits_per_second / 1e6'
```

The phone runs `iperf3 -c 10.45.100.1 -u -b <bitrate>M -t <duration> -R -l 1300 -J`: UDP, downlink (`-R`), 1300-byte datagrams. The response is the iperf3 JSON. Test runs read `end.sum` for the average and `intervals[].sum` for the timeseries.

## Airplane mode

```bash
curl -s -X POST http://localhost:5000/ue/airplane/on
curl -s -X POST http://localhost:5000/ue/airplane/off
curl -s -X POST http://localhost:5000/ue/airplane/toggle
```

Uses `cmd connectivity airplane-mode enable|disable`. Test runs cycle it before each measurement to force a new attach.

## Limits

- Only one phone. The serial `R5CN30TMBYR` is fixed in `_run_adb`.
- All requests share one SSH connection, and each UE route closes it when done. Two UE requests at the same time can break each other.
- Any SSH or adb error comes back as a `null` field, not an error status.
- `capture_radio_log` runs `ssh` as a subprocess without port 24 or the password and fails as written.
