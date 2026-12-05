# Research: MCU Reset Reason Reporting

## R1. How the field reaches `MachineState.update()`

- **Finding**: `views/machine.py::update()` pops `machine_name` and calls
  `machine.update(users, **data)`; `Machine.update()` forwards `**kwargs` to
  `MachineState.update()`, which has fixed keyword arguments. An unknown key raises
  `TypeError` → HTTP 500.
- **Decision**: add `reset_reason: Optional[Any] = None` to `MachineState.update()` and
  `reset_reason: Optional[str]` to the `MachineUpdateRequest` pydantic model (used for
  OpenAPI docs only; requests are not validated against it).
- **Alternatives**: making the view drop all unknown keys would remove the rollout-order
  hazard for future fields, but changes behaviour beyond this issue. Not done.

## R2. Can the first heartbeat after boot carry an empty reason?

- **Finding**: the firmware's first POST is triggered by `wifi.on_connect`, a few seconds
  after boot. ESPHome's `debug` component publishes the `reset_reason` text sensor from
  `DebugComponent::dump_config()` (seen in the 2025.2.2 source; to be re-checked against
  2026.10.2 during implementation), which runs once setup has finished. The order of the
  two is not guaranteed by anything in the config, and a text sensor that has not
  published has `state == ""`.
- **Decision**: the server treats `""` as unknown, and if a reboot was detected with an
  unknown reason it reports the reason once when a later heartbeat supplies it (spec
  FR-006). The firmware sends whatever the sensor holds on every heartbeat.
- **Rationale**: without the follow-up, whether the feature works at all would depend on
  boot timing that cannot be tested here (no hardware). The follow-up costs one persisted
  boolean and one branch.
- **Alternatives**: (a) have the firmware delay its first POST until the sensor has a
  value: delays relay/LCD recovery after boot, rejected on safety grounds; (b) compute
  the reason in the lambda with `esp_reset_reason()`: duplicates ESPHome's mapping table
  in YAML; (c) server delays the reboot notice until a reason arrives: old firmware would
  never notify.

## R3. Which reason belongs to a detected reboot

- **Decision**: only the reason carried by the heartbeat that reveals the reboot (or a
  later one, per R2). On reboot the stored reason is overwritten, with `None` if the
  heartbeat had none, so a value stored before the reboot is never reported for it.
  On non-reboot heartbeats a missing reason leaves the stored value alone.

## R4. Normalization

- **Decision**: `str` → stripped; empty → `None`; longer than 100 characters → truncated;
  any non-`str` JSON type → `None`. Display value for `None` is `unknown`.
- **Rationale**: ESPHome's longest reason string is about 50 characters. The value goes
  into Slack, logs and a Prometheus label, so it is bounded; it must never raise.

## R5. Prometheus exposure

- **Decision**: gauge `machine_reset_reason_info{machine_name, display_name, reset_reason}`
  with value 1, built with the existing `LabeledGaugeMetricFamily`. `reset_reason="unknown"`
  when none stored.
- **Alternatives**: adding a `reset_reason` label to `machine_uptime_seconds` would change
  that series' identity at every reboot and break existing dashboard queries/joins.
  prometheus-client's `InfoMetricFamily` would work but the codebase's own labeled family
  is what every other per-machine metric uses.

## R6. Firmware verification

- **Decision**: validate the edited YAML with `esphome config` (ESPHome 2026.10.2 in a
  scratch virtualenv, placeholder secrets) and compile if the toolchain download is
  practical. On-device behaviour is confirmed at flashing time; noted in the PR.
