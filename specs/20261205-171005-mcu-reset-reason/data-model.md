# Data Model: MCU Reset Reason Reporting

## MachineState (new attributes)

| Attribute | Type | Default | Persisted | Meaning |
|-----------|------|---------|-----------|---------|
| `reset_reason` | `Optional[str]` | `None` | yes | Latest normalized reset reason reported by the MCU for its current boot; `None` = unknown |
| `reset_reason_pending` | `bool` | `False` | yes | A reboot was detected with an unknown reason and no reason has arrived since |

Both are added to the dict written by `_save_cache()`. `_load_from_cache()` needs no
change: missing keys keep the `__init__` defaults.

## Normalization (`reset_reason` request value → stored value)

| Input | Stored |
|-------|--------|
| absent / `null` | `None` |
| non-string (number, bool, list, object) | `None` |
| `""` or whitespace only | `None` |
| string | stripped, truncated to 100 characters |

## State transitions (inside `MachineState.update()`, `r` = normalized reason)

| Condition | Effect |
|-----------|--------|
| `uptime < self.uptime` (reboot) | log + `AUTH` + Slack with `r or "unknown"`; `reset_reason = r`; `reset_reason_pending = (r is None)` |
| no reboot, `r` set, `reset_reason_pending` | one follow-up log line + Slack admin message; `reset_reason = r`; `reset_reason_pending = False` |
| no reboot, `r` set, not pending | `reset_reason = r`; nothing logged |
| no reboot, `r` is `None` | no change |

A heartbeat with no `uptime` is never a reboot and follows the "no reboot" rows.
