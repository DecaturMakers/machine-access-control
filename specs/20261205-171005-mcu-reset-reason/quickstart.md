# Quickstart: MCU Reset Reason Reporting

## Verify the server change

```bash
nox -s tests -- tests/views/test_machine.py tests/views/test_prometheus.py tests/models/test_machine_state.py
nox -s tests
nox -s mypy
nox -s pre-commit
```

By hand against a local server (`poetry run mac-server`, with a machine named `esp32test`
in `machines.json`):

```bash
U=http://localhost:5000/api/machine/update
B='"machine_name":"esp32test","oops":false,"rfid_value":"","wifi_signal_db":-58,"wifi_signal_percent":84,"internal_temperature_c":50'
curl -s -H 'Content-Type: application/json' -d "{$B,\"uptime\":100}" $U
# reboot, reason known: both log lines carry the reason
curl -s -H 'Content-Type: application/json' -d "{$B,\"uptime\":5,\"reset_reason\":\"Reset due to task watchdog\"}" $U
# reboot, reason empty, then reported late: "unknown", then one follow-up line
curl -s -H 'Content-Type: application/json' -d "{$B,\"uptime\":2,\"reset_reason\":\"\"}" $U
curl -s -H 'Content-Type: application/json' -d "{$B,\"uptime\":12,\"reset_reason\":\"Reset due to power-on event\"}" $U
curl -s http://localhost:5000/metrics | grep machine_reset_reason_info
```

## Rollout

1. Release and deploy the server.
2. Only then flash units with the updated `esphome-configs/2026.10.2/no-current-input.yaml`.
   New firmware against an old server gets HTTP 500 on every heartbeat, which the firmware
   counts as POST failures until its liveness watchdog reboots it.
3. After flashing a unit, its reboot shows up in Slack and in the `docker-mac-server` logs
   with the reason.
