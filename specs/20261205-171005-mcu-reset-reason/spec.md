# Feature Specification: MCU Reset Reason Reporting

**Feature Branch**: `robot-army/issue-219-report-esp32-reset-reason-from-mcus-log`
**Created**: 2026-12-05
**Status**: Draft
**Input**: GitHub issue DecaturMakers/machine-access-control #219: "Report ESP32 reset reason from MCUs; log it and include it in reboot Slack notifications"

## Background

When a machine control unit (MCU) hangs and later comes back, administrators cannot tell *how* it came back: a power cycle, a watchdog, a brownout, a crash, or a deliberate software restart. Since mid-November 2026 there have been eight hangs across four units (including one that held a relay on for three days), and every one ended with a restart whose cause was invisible.

The newest firmware already knows why the chip last reset, but it only exposes that to a live diagnostic connection that nothing subscribes to. The reason is lost unless someone happens to be watching at the moment of the restart.

## User Scenarios & Testing *(mandatory)*

### User Story 1 - See why a control unit restarted (Priority: P1)

An administrator investigating a hung or misbehaving control unit wants to know why it restarted. When the server notices that a unit has restarted, the reason the unit reports is recorded in the server's logs (which are retained and searchable after the fact) and shown in the restart notice posted to the Slack admin channel.

**Why this priority**: This is the whole point of the feature. Without it, each hang investigation ends at "it restarted, cause unknown".

**Independent Test**: Send the server a heartbeat for a machine with a higher uptime, then one with a lower uptime and a reset reason. Check that the server log lines for the restart and the Slack admin message both contain that reason.

**Acceptance Scenarios**:

1. **Given** a machine that has been checking in, **When** a heartbeat arrives with a lower uptime than the last one and a reset reason of "Reset due to task watchdog", **Then** the server's restart log line and its authentication-log restart warning both include "Reset due to task watchdog".
2. **Given** the same situation with Slack configured, **When** the restart is detected, **Then** the Slack admin message reads like `Machine Bronte has rebooted (reset reason: Reset due to task watchdog).`
3. **Given** a machine that reports a reset reason on every heartbeat, **When** heartbeats arrive with increasing uptime (no restart), **Then** no restart log line or Slack message is produced, and the server simply remembers the latest reported reason.

---

### User Story 2 - Units that do not report a reason keep working (Priority: P1)

Control units are flashed one at a time and long after the server is upgraded. A unit running older firmware, which does not report a reset reason, must behave exactly as before. A unit running new firmware must be accepted by the upgraded server rather than rejected.

**Why this priority**: The server and the units are deployed independently. If the server rejected new-firmware heartbeats, or changed behaviour for old-firmware ones, machines would stop working or units would restart themselves repeatedly.

**Independent Test**: Send heartbeats with no reset reason, with an empty reset reason, and with a reset reason; all are accepted and return the normal response. Trigger a restart with no reason and check the notice says the reason is unknown.

**Acceptance Scenarios**:

1. **Given** a unit on older firmware, **When** it sends a heartbeat with no reset reason, **Then** the server accepts it and responds exactly as it does today.
2. **Given** a unit on older firmware, **When** the server detects it has restarted, **Then** the log lines and the Slack admin message say the reset reason is unknown (e.g. `Machine Bronte has rebooted (reset reason: unknown).`).
3. **Given** a unit on new firmware, **When** it sends a heartbeat that includes a reset reason, **Then** the server accepts it and responds normally (it is not rejected as an unrecognised field).
4. **Given** a unit that sends an empty or whitespace-only reset reason, **When** the heartbeat is processed, **Then** the server treats the reason as unknown.

---

### User Story 3 - Reason that arrives after the restart was noticed (Priority: P2)

Immediately after a unit boots, its first heartbeat may go out before the unit has worked out its reset reason, so the server notices the restart with the reason still unknown. When a later heartbeat from the same boot carries the reason, the server records it once, in the logs and in Slack, so the reason is still captured.

**Why this priority**: Without this, the feature could silently fail in exactly the case it exists for, depending on boot timing. It is lower than P1 because the firmware is also expected to avoid the gap where it can.

**Independent Test**: Trigger a restart with an empty reason, then send a further heartbeat with a reason. Check that one follow-up log line and one Slack admin message carry the reason, and that later heartbeats produce nothing more.

**Acceptance Scenarios**:

1. **Given** a restart was detected with an unknown reason, **When** a later heartbeat from that unit carries a reset reason, **Then** the server logs it and posts one Slack admin message such as `Machine Bronte reset reason for last reboot: Reset due to task watchdog.`
2. **Given** that follow-up has been made, **When** further heartbeats arrive with the same reason, **Then** nothing more is logged or posted about it.
3. **Given** a restart was detected with a known reason, **When** later heartbeats repeat that reason, **Then** no follow-up is logged or posted.

---

### User Story 4 - Units report their reset reason (Priority: P2)

The current control-unit firmware includes its reset reason in every heartbeat it sends to the server, so the server has it whenever it notices a restart.

**Why this priority**: The server side is useful only once units send the value, but the server change must be deployed first, so this ships as the second step.

**Independent Test**: Validate/compile the firmware configuration and confirm the heartbeat it builds contains the reset reason field.

**Acceptance Scenarios**:

1. **Given** a unit running the updated firmware, **When** it sends any heartbeat (not only the first after boot), **Then** the heartbeat includes its reset reason.
2. **Given** a unit that has just booted and not yet determined its reset reason, **When** it sends a heartbeat, **Then** the heartbeat is still sent and the reason is empty (which the server treats as unknown).

---

### User Story 5 - Reset reason visible in monitoring (Priority: P3)

An administrator looking at the monitoring dashboards can see each machine's most recently reported reset reason alongside its uptime, without searching logs.

**Why this priority**: Convenience on top of the log and Slack record; the issue lists it as optional.

**Independent Test**: Report a reset reason for a machine, then read the server's metrics and find that machine's reset reason there.

**Acceptance Scenarios**:

1. **Given** a machine that has reported a reset reason, **When** the metrics are read, **Then** they show that machine's latest reset reason.
2. **Given** a machine that has never reported a reset reason, **When** the metrics are read, **Then** that machine shows the reason as unknown, and metrics collection does not fail.

---

### Edge Cases

- **Server restart or upgrade**: state saved by the previous server version has no reset reason. It loads without error and the reason is unknown until reported.
- **Stale reason**: a unit on old firmware restarts after the server had (somehow) stored a reason for it earlier. The restart notice uses only what the restart-detecting heartbeat reported, never a stale stored value.
- **Unexpected value type or very long value**: a reset reason that is not text, or is unreasonably long, must not cause the heartbeat to be rejected or the machine to stop operating. It is treated as unknown or truncated.
- **Slack not configured or failing**: restart handling and the heartbeat response proceed as they do today.
- **Restart while a member is logged in**: existing restart behaviour (ending the session, clearing the relay) is unchanged; only the wording of the log lines and the Slack message changes.
- **Reason arrives late on a unit that restarts again first**: the follow-up applies to the most recent restart only.

## Requirements *(mandatory)*

### Functional Requirements

- **FR-001**: The server MUST accept an optional reset reason in each control-unit heartbeat, and MUST respond exactly as it does today whether the reason is present, absent or empty.
- **FR-002**: The server MUST remember the most recently reported reset reason for each machine, and keep it across server restarts.
- **FR-003**: The server MUST treat an absent, empty or whitespace-only reset reason as "unknown".
- **FR-004**: When the server detects that a control unit has restarted, it MUST include the reset reason reported in that same heartbeat (or "unknown") in the general log line for the restart and in the authentication-log restart warning.
- **FR-005**: When the server detects a restart and Slack is configured, the Slack admin restart message MUST include the reset reason, in the form `Machine <name> has rebooted (reset reason: <reason>).`, using "unknown" when no reason was reported.
- **FR-006**: If a restart was detected with an unknown reason and a later heartbeat from that unit reports a reason before the next restart, the server MUST record that reason exactly once in the logs and (when configured) the Slack admin channel.
- **FR-007**: The server MUST NOT log or post anything about the reset reason on ordinary heartbeats where no restart was detected and no late reason is outstanding.
- **FR-008**: A reset reason of an unexpected type or excessive length MUST NOT cause the heartbeat to fail; all existing machine-control behaviour on restart MUST be unchanged.
- **FR-009**: State saved by an earlier server version (with no reset reason) MUST load without error.
- **FR-010**: The server's monitoring metrics MUST expose each machine's most recently reported reset reason (or "unknown").
- **FR-011**: The current control-unit firmware configuration MUST include the unit's reset reason in every heartbeat, and its comments MUST no longer state that the reason cannot be sent.
- **FR-012**: Documentation MUST describe the new heartbeat field, the changed restart log/Slack wording, the new metric, and the required rollout order (server before firmware).

### Key Entities

- **Reset reason**: short human-readable text supplied by a control unit describing why it last restarted (for example power-on, task watchdog, brownout, crash, software restart). Optional; "unknown" when not supplied.
- **Machine state**: gains the latest reported reset reason and whether a restart is still waiting for its reason.

## Success Criteria *(mandatory)*

### Measurable Outcomes

- **SC-001**: For every restart of a unit running the updated firmware, an administrator can find the reset reason in the retained server logs after the fact, without having been watching at the time.
- **SC-002**: Every Slack admin restart notice states a reset reason or says it is unknown.
- **SC-003**: Units on older firmware show no change in behaviour: 100% of their heartbeats are accepted with the same responses as before.
- **SC-004**: Heartbeats from updated firmware are never rejected by the upgraded server because of the new field.
- **SC-005**: An administrator can read each machine's latest reset reason from the monitoring metrics.

## Assumptions

- Rollout order is server first, then firmware. Firmware that sends the field to a server without this change has every heartbeat rejected; this feature does not try to protect against that ordering beyond documenting it.
- Only the newest firmware configuration (`esphome-configs/2026.10.2/no-current-input.yaml`) is changed. Older firmware configurations are left alone and remain supported through the "absent" path.
- The reset reason text is whatever the firmware supplies; the server does not interpret, classify or validate it against a list.
- The reset reason is not added to the status-change webhook payload or to the machine status API; the issue does not ask for it and no consumer needs it.
- Firmware cannot be flashed or tested on hardware in this work; it is verified by configuration validation/compile only, and on-device behaviour is confirmed at flashing time.
