# Implementation Plan: MCU Reset Reason Reporting

**Branch**: `robot-army/issue-219-report-esp32-reset-reason-from-mcus-log` | **Date**: 2026-12-05 | **Spec**: [spec.md](spec.md)
**Input**: Feature specification from `specs/20261205-171005-mcu-reset-reason/spec.md`

## Summary

`POST /api/machine/update` gains an optional `reset_reason` string. `MachineState.update()`
normalizes it (non-string, empty or whitespace → unknown; capped at 100 characters), stores
the latest value in the persisted machine state, and on reboot detection includes it in the
`dm_mac.models.machine` warning, the `AUTH` warning and the Slack admin message
(`Machine X has rebooted (reset reason: Y).`). If the reboot was detected with no reason, the
first later heartbeat that carries one produces a single follow-up log line and Slack admin
message. A `machine_reset_reason_info` Prometheus gauge exposes the latest value as a label.
The 2026.10.2 firmware config sends the debug text sensor's state in every heartbeat.

## Technical Context

**Language/Version**: Python 3.13 (per `pyproject.toml`); ESPHome 2026.10.2 YAML + C++ lambdas
**Primary Dependencies**: Quart, pydantic (request schema docs), prometheus-client; no new dependencies
**Storage**: per-machine pickle under `MACHINE_STATE_DIR` (two new keys)
**Testing**: pytest + pytest-asyncio via `nox -s tests`; firmware by `esphome config` / `esphome compile` only
**Target Platform**: Linux server / Docker image; ESP32 (esp-idf) control units
**Project Type**: web service (single project) plus firmware config
**Performance Goals**: none; one string comparison per heartbeat
**Constraints**: heartbeats without the field behave exactly as today; nothing new may raise in the heartbeat path
**Scale/Scope**: 4 source files, 1 firmware config, tests, docs

## Constitution Check

*GATE: Must pass before Phase 0 research. Re-checked after Phase 1 design.*

| Principle | Assessment |
|-----------|------------|
| I. Safety & Reliability | Relay/RFID handling in `_handle_reboot()` is untouched; only message text changes and one optional argument is added. Normalization accepts any JSON type without raising, so a bad value cannot turn a heartbeat into a 500. The late-reason Slack call follows the existing `admin_log` pattern used by the reboot message. PASS |
| II. Testing Discipline | New tests: field accepted / absent / empty / wrong type / over-long; reason in both log lines and Slack at reboot; "unknown" wording; late reason reported once; stale reason not reused; old pickle loads; Prometheus sample. Existing fixtures used; no network. PASS |
| III. Simplicity & YAGNI | No new module, class or dependency. Two state attributes, one small normalizing helper, one gauge. Not added to the webhook payload or `/api/machines` (nothing consumes it). The late-reason follow-up is the one addition beyond the issue text; justified in research.md R2. PASS |
| IV. Backward Compatibility | The new request field is additive and optional. Old firmware is unaffected. Pickles from older servers load (attributes default; `_load_from_cache` already ignores/defaults missing keys), and newer pickles load on older servers (unknown keys are skipped by the existing `hasattr` check). Slack reboot text changes from `has rebooted.` to `has rebooted (reset reason: …).`; called out in docs. New firmware against an old server is a documented rollout-order constraint (server first). PASS |
| V. Documentation | `docs/source/http-api.rst`/view docstring (field), `docs/source/admin.rst` (metric), `docs/source/slack.rst` (message), `docs/source/hardware.rst` or firmware comments (rollout order), `CLAUDE.md`. PASS |
| Operational: Logging / Monitoring | Reboot is logged at WARNING on both the module logger and `AUTH`, now with the reason; new metric on `/metrics`. PASS |

Post-design re-check: unchanged, PASS. No complexity tracking entries.

## Project Structure

### Documentation (this feature)

`specs/20261205-171005-mcu-reset-reason/`: `spec.md`, `plan.md`, `research.md`,
`data-model.md`, `contracts/machine-update.md`, `quickstart.md`, `tasks.md`.

### Source Code (repository root)

- `src/dm_mac/models/machine.py`: `MachineState` attributes, `_save_cache()` keys, `update()` argument and reboot/late-reason logic, `_handle_reboot()` messages
- `src/dm_mac/models/api_schemas.py`: `MachineUpdateRequest.reset_reason`
- `src/dm_mac/views/machine.py`: docstring only (data is already passed through as `**data`)
- `src/dm_mac/views/prometheus.py`: `machine_reset_reason_info`
- `esphome-configs/2026.10.2/no-current-input.yaml`: sensor `id`, heartbeat field, comment
- `tests/views/test_machine.py`, `tests/views/test_prometheus.py`, `tests/models/test_machine_state.py`
- `docs/source/*.rst`, `CLAUDE.md`

**Structure Decision**: All server logic stays in `MachineState`, next to the existing
uptime/reboot handling. No new module.

## Complexity Tracking

None.
