# Tasks: MCU Reset Reason Reporting

**Input**: Design documents from `specs/20261205-171005-mcu-reset-reason/`
**Prerequisites**: plan.md, spec.md, research.md, data-model.md, contracts/machine-update.md

**Tests**: Included. The issue asks for them and the constitution (II) requires them.

## Phase 1: Setup

No setup needed: no new dependencies, modules or configuration.

## Phase 2: Foundational (blocks all server stories)

- [ ] T001 Add `reset_reason: Optional[str] = None` and `reset_reason_pending: bool = False` attributes to `MachineState.__init__()` and both keys to the dict in `_save_cache()` in `src/dm_mac/models/machine.py`
- [ ] T002 Add module constant `RESET_REASON_MAX_LEN = 100` and a `_normalize_reset_reason(value: Any) -> Optional[str]` helper (non-`str` → `None`; strip; empty → `None`; truncate) in `src/dm_mac/models/machine.py`
- [ ] T003 Add the `reset_reason: Optional[Any] = None` keyword argument to `MachineState.update()` in `src/dm_mac/models/machine.py`, normalize it, and store it on non-reboot heartbeats when not `None` (data-model.md transitions, rows 3-4)

## Phase 3: User Story 1 - See why a control unit restarted (P1)

**Independent test**: heartbeat with higher uptime, then lower uptime plus a reason → reason in both log lines and the Slack message.

- [ ] T004 [US1] In the `uptime < self.uptime` branch of `MachineState.update()` in `src/dm_mac/models/machine.py`, append `(reset reason: %s)` to the warning, pass the normalized reason to `_handle_reboot()`, and set `reset_reason` / `reset_reason_pending` per data-model.md row 1
- [ ] T005 [US1] Change `_handle_reboot()` in `src/dm_mac/models/machine.py` to take `reset_reason: Optional[str]` and include `reason or "unknown"` in the `AUTH` warning and in `slack.admin_log()` using the wording in `contracts/machine-update.md`
- [ ] T006 [US1] Update the existing reboot tests' expected Slack text and add tests for reason present at reboot (caplog for both loggers, Slack call, stored state) and for no log/Slack on ordinary heartbeats carrying a reason, in `tests/views/test_machine.py`

## Phase 4: User Story 2 - Units that do not report a reason keep working (P1)

**Independent test**: heartbeats with the field absent, empty and present all return 200 with the normal body; a reboot with no reason says "unknown".

- [ ] T007 [P] [US2] Add `reset_reason: Optional[str]` (default `None`) with a description to `MachineUpdateRequest` in `src/dm_mac/models/api_schemas.py`, and document the key in the `update()` docstring in `src/dm_mac/views/machine.py`
- [ ] T008 [US2] Add tests in `tests/views/test_machine.py`: field present → 200; reboot with field absent → "unknown" in log lines and Slack; empty / whitespace / non-string / over-long values → 200 and treated as unknown or truncated; stale stored reason is not reused for a reboot without one
- [ ] T009 [P] [US2] Add tests in `tests/models/test_machine_state.py`: a pickle without the new keys loads with defaults; the new keys round-trip through `_save_cache()` / `_load_from_cache()`

## Phase 5: User Story 3 - Reason that arrives after the restart was noticed (P2)

**Independent test**: reboot with empty reason, then a heartbeat with a reason → one follow-up log line and Slack message; nothing on later heartbeats.

- [ ] T010 [US3] In `MachineState.update()` in `src/dm_mac/models/machine.py`, when no reboot is detected, a reason is supplied and `reset_reason_pending` is set: log the follow-up warning, send the Slack admin message (when configured) and clear the flag (data-model.md row 2)
- [ ] T011 [US3] Add tests in `tests/views/test_machine.py`: late reason reported exactly once (with and without Slack); no follow-up when the reboot already had a reason

## Phase 6: User Story 4 - Units report their reset reason (P2)

**Independent test**: `esphome config` accepts the file and the generated heartbeat lambda contains `reset_reason`.

- [ ] T012 [P] [US4] In `esphome-configs/2026.10.2/no-current-input.yaml`: give the debug `reset_reason` text sensor `id: reset_reason_sensor`, add `root["reset_reason"] = id(reset_reason_sensor).state;` to the `post_to_mac` JSON lambda, and rewrite the comment above `debug:` (sent on every heartbeat; may be empty on the first POST after boot; server must be deployed first)
- [ ] T013 [US4] Validate `esphome-configs/2026.10.2/no-current-input.yaml` with `esphome config` (ESPHome 2026.10.2, placeholder secrets in a scratch directory) and compile it if the toolchain download is practical; record the result for the PR description

## Phase 7: User Story 5 - Reset reason visible in monitoring (P3)

**Independent test**: `/metrics` contains `machine_reset_reason_info` with the stored reason or `unknown`.

- [ ] T014 [P] [US5] Add the `machine_reset_reason_info` gauge (labels `machine_name`, `display_name`, `reset_reason`; value 1) to `PromCustomCollector.collect()` in `src/dm_mac/views/prometheus.py`
- [ ] T015 [US5] Update the expected output and add a known-reason case in `tests/views/test_prometheus.py`

## Phase 8: Polish

- [ ] T016 [P] Update docs: request field in `docs/source/http-api.rst` (if the request body is described there), metric sample in `docs/source/admin.rst`, reboot message in `docs/source/slack.rst` (if Slack messages are listed), rollout order next to the firmware reference in `docs/source/hardware.rst`, and the Request Flow / reboot notes in `CLAUDE.md`
- [ ] T017 Run `nox -s tests`, `nox -s mypy`, `nox -s pre-commit` and `nox -s docs`; fix anything they report
- [ ] T018 Review the diff against the Constitution Check in `plan.md`

## Dependencies

- T001 → T002 → T003 → everything in Phases 3-5 and 7 (same file for most; do `machine.py` tasks in order).
- US1 (T004-T006) before US3 (T010-T011): the late-reason path depends on the pending flag set at reboot.
- US4 (T012-T013) and T007, T009, T014 touch other files and can run in parallel with the `machine.py` work.
- Deployment order (not task order): server release before any unit is flashed with T012's firmware.

## Implementation strategy

MVP is Phases 2-4 (server accepts the field, logs and Slacks it, old firmware unaffected).
Phases 5-7 add the late-reason follow-up, the firmware change and the metric. Everything
ships in one PR; the firmware file only takes effect when a unit is flashed.
