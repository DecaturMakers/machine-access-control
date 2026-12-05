# Contract: reset reason in the MCU↔server protocol and operator outputs

## `POST /api/machine/update` request

New optional key:

| Key | Type | Required | Notes |
|-----|------|----------|-------|
| `reset_reason` | string | no | Why the MCU last reset, as free text (e.g. `Reset due to task watchdog`). Sent on every heartbeat by firmware that supports it. Absent, `null`, empty, whitespace or non-string values mean "unknown". Longer than 100 characters is truncated. |

Response body and status codes are unchanged.

## Log lines on reboot detection

- logger `dm_mac.models.machine`, WARNING:
  `Uptime of <new> is less than last uptime of <old>; machine control unit has rebooted (reset reason: <reason|unknown>)`
- logger `AUTH`, WARNING:
  `Machine <display_name> rebooted (reset reason: <reason|unknown>); resetting relay and RFID state`

## Log line for a late reason

- logger `dm_mac.models.machine`, WARNING:
  `Machine <display_name> reported reset reason for last reboot: <reason>`

## Slack admin channel

- On reboot: `Machine <display_name> has rebooted (reset reason: <reason|unknown>).`
- Late reason: `Machine <display_name> reset reason for last reboot: <reason>.`

## Prometheus

```
# HELP machine_reset_reason_info The reset reason most recently reported by the machine's control unit
# TYPE machine_reset_reason_info gauge
machine_reset_reason_info{display_name="hammer",machine_name="hammer",reset_reason="unknown"} 1.0
```
