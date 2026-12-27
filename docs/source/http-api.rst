HTTP API
========

This page documents the HTTP API exposed by the MAC server.

The OpenAPI spec is also available at ``/openapi.json`` on a running server,
with interactive documentation at ``/docs`` (Swagger UI) and ``/redocs`` (ReDoc).

.. openapi:: openapi.json

State Save Timeout (HTTP 503)
-----------------------------

The endpoints that mutate machine state —

* ``POST /api/machine/update``,
* ``POST /api/machine/oops/<machine_name>`` and
  ``DELETE /api/machine/oops/<machine_name>``,
* ``POST /api/machine/locked_out/<machine_name>`` and
  ``DELETE /api/machine/locked_out/<machine_name>``

— bound the time spent persisting state to disk to
``STATE_SAVE_TIMEOUT_SEC`` (2.0 seconds). If the underlying disk hangs
and the write exceeds this budget, the handler returns:

For ``POST /api/machine/update`` (firmware-facing):

::

    HTTP/1.1 503 Service Unavailable
    Content-Type: application/json

    {"error": "state save timeout"}

For the admin endpoints (``POST/DELETE`` on ``/api/machine/oops/<name>``
and ``/api/machine/locked_out/<name>``), the response body includes
``action_applied: true`` to indicate that the requested state mutation
took effect in memory even though persistence timed out — these
actions also send Slack notifications in a fire-and-forget fashion,
which cannot be rolled back, so the action *is* live and the next
successful save will catch up:

::

    HTTP/1.1 503 Service Unavailable
    Content-Type: application/json

    {"error": "state save timeout", "action_applied": true}

For the firmware-facing endpoint, the 503 response is the recommended
path for the MCU to recover from a stuck disk on the server: it sees a
clean error, leaves its current relay state alone, and retries on its
next 10-second heartbeat. Without this bound, a slow-but-eventually
successful 200 response can wedge the firmware via ESPHome
``http_request`` issues such as `#6677
<https://github.com/esphome/issues/issues/6677>`_.

Each timeout increments the per-machine ``mac_state_save_timeouts_total``
Prometheus counter. A Slack notification is posted to
``SLACK_CONTROL_CHANNEL_ID`` *exactly once*, on the transition from 1
to 2 lifetime timeouts for a given machine; subsequent timeouts under a
sustained disk hang do not re-page (operators monitoring the Prometheus
counter can alert on continued growth).

Second Relay Protocol Additions
-------------------------------

``POST /api/machine/update`` accepts an optional additive request field and emits
an additive response field to support the per-machine ``second_relay``
configuration (see :ref:`configuration.machines-json.second_relay`):

* Request — ``second_relay_state`` (boolean, optional): The actual current
  state of the second relay as known to the MCU. Reported by firmware that
  drives a second relay; older firmware omits this field. The server uses
  this for observability only and never for authorization decisions.
* Response — ``second_relay`` (boolean, always emitted, defaults to
  ``false``): Desired state of the second relay. For machines without
  ``second_relay`` configured this is always ``false``. Firmware that does
  not know about this field simply ignores it.

.. _http-api.reset-reason:

MCU Reset Reason
----------------

``POST /api/machine/update`` accepts an optional additive request field,
``reset_reason`` (string): why the ESP32 last reset, as free text from
ESPHome's ``debug`` component (for example ``Reset due to power-on event``,
``Reset due to task watchdog``, ``Brownout reset (software or hardware)`` or
``Software reset via esp_restart``). Firmware that supports it sends it on
every update. A missing, empty or non-string value means "unknown"; values
longer than 100 characters are truncated. The response is not affected.

The server stores the latest value and reports it only when it detects that
the MCU has rebooted (see :ref:`http-api.stale-updates`):

* a ``WARNING`` log line from ``dm_mac.models.machine``: ``Uptime of 3.5 is
  less than last uptime of 1000.0; machine control unit has rebooted (reset
  reason: Reset due to task watchdog)``, or, for a reboot detected by a boot
  ID change without a lower uptime, ``Boot ID changed from 1a2b3c4d to
  deadbeef (uptime 119.0, last uptime 93.0); machine control unit has
  rebooted (reset reason: Reset due to task watchdog)``
* a ``WARNING`` log line from the ``AUTH`` logger: ``Machine hammer rebooted
  (reset reason: Reset due to task watchdog); resetting relay and RFID state``
* a message in the Slack control channel, if Slack is configured (see
  :ref:`slack.reboot`).

Units running firmware that does not send the field are reported with
``reset reason: unknown``. The first update after boot can also arrive before
the MCU has determined its reset reason; in that case the reboot is reported
as ``unknown`` and the reason is reported once, when a later update carries
it: ``Machine hammer reported reset reason for last reboot: Reset due to task
watchdog``.

The latest value is also exposed as the ``reset_reason`` label of the
``machine_reset_reason_info`` Prometheus metric.

.. warning::

   Deploy a server version that accepts ``reset_reason`` (0.16.0 or later)
   **before** flashing any unit with firmware that sends it. Older servers
   answer every update that contains the field with HTTP 500; the firmware
   counts those as failed POSTs and its liveness watchdog eventually reboots
   the unit.

.. _http-api.firmware-version:

MCU Firmware Version
--------------------

``POST /api/machine/update`` accepts an optional request field,
``firmware_version`` (string): the version of the ESPHome configuration the
unit was built from, i.e. the machine-access-control release it shipped in.
Non-string values count as missing; values longer than 64 characters are
truncated. It is only stored, and exposed as the ``version`` label of the
``machine_firmware_info`` Prometheus metric (``unknown`` if the unit does not
send it).

Deploy server version 0.19.0 or later before flashing any unit with firmware
that sends it (see the warning above).

.. _http-api.stale-updates:

MCU Reboots, Stale Updates and Boot ID
--------------------------------------

On a lossy WiFi link an update can reach the server tens of seconds late,
after updates the MCU sent later (the ESP's TCP stack keeps retransmitting a
request after the firmware's HTTP client has given up on it). Such a stale
update reports a lower ``uptime`` than the last one, just like the first
update after a reboot.

``POST /api/machine/update`` accepts an optional request field, ``boot_id``
(string): a random ID the MCU generates once per boot (for example the hex of
a random 32-bit value). Blank or non-string values count as missing; values
longer than 64 characters are truncated. The server stores the latest value
for each machine, and the one before it (the previous boot's).

* An update carrying the **previous** boot's ID was sent before the last
  reboot and is stale.
* If the update and the stored state both have a boot ID, a **different** ID
  means the MCU rebooted, whatever its uptime; the **same** ID with a lower
  uptime means the update is stale, whatever its RFID value.
* Otherwise (older firmware, or the first update carrying a boot ID), a lower
  uptime means a reboot if it is more than ``STALE_UPDATE_WINDOW_SEC`` (120)
  seconds lower than the stored uptime, or below ``FRESH_BOOT_UPTIME_SEC``
  (60) seconds. A smaller drop is a stale update only if the update's RFID
  value matches the stored one and the Oops button is not pressed; otherwise
  it is handled as a reboot, so that a real reboot whose first successful
  POST came late cannot keep the old session and relay going. These
  thresholds come from production data: late updates were 13-47 s behind with
  uptimes of at least 127 s, while real reboots looked like 1728 → 183 and
  250 → 2.

A stale update is not applied, with one exception: if its Oops button is
pressed, the machine is Oopsed as usual (the button-press POST can arrive
late, and Oops only moves the machine toward safe). None of its other values
(RFID, uptime, WiFi, amps, reset reason, boot ID) are used and no reboot is
handled. The machine's ``last_checkin`` time is updated. The server logs a ``WARNING``
(``Ignoring stale update from machine hammer: uptime of 1156.0 is less than
last uptime of 1203.0 ...``), increments the ``mac_stale_updates_total``
Prometheus counter, and answers with HTTP 200 and the machine's current
desired state.

Without a boot ID, two kinds of reboot can go undetected: one whose first
successful POST comes more than 60 s after boot, within 120 s of uptime below
the last stored update, *and* with the same card still in the reader (the
session then correctly continues); and one where the stored uptime was itself
from a stale update. Firmware that sends ``boot_id`` detects both.

Deploy a server version that accepts ``boot_id`` before flashing any unit with
firmware that sends it (see the warning above).

The ``display`` field is byte-identical between pre-feature and post-feature
servers for any given (machine, operator, machine state) tuple. ``second_relay``
configuration never causes LCD changes.

Machine Status API
------------------

``GET /api/machines``

Returns the current status of every configured machine as JSON, sorted by
machine name. This read-only endpoint is intended for external consumers (such
as the `Equipment Status Board
<https://github.com/DecaturMakers/equipment-status-board>`_) to poll or
reconcile machine state. It is included in the OpenAPI spec above. Each machine
entry has the shape:

::

    {
      "name": "planer",
      "display_name": "Planer",
      "status": "in_use",
      "relay": true,
      "oops": false,
      "locked_out": false,
      "current_user": {"account_id": "123", "full_name": "Jane Doe"},
      "last_checkin": 1720000000.0,
      "last_update": 1720000000.0
    }

``status`` is a derived summary — one of ``locked_out``, ``oops``, ``in_use``,
``idle``, or ``unknown`` (never checked in). ``current_user`` is ``null`` when
no user is logged in. ``last_checkin`` and ``last_update`` are epoch seconds:
``last_checkin`` is ``null`` until the machine's first check-in, and
``last_update`` is ``null`` until its first *meaningful* state change. These are
independent — a machine that has only sent idle heartbeats has a ``last_checkin``
while ``last_update`` is still ``null``.

.. _http-api.status-webhook:

Status-Change Webhook
---------------------

When the ``STATUS_WEBHOOK_URL`` environment variable is set (see
:ref:`configuration.env-vars`), the server POSTs a JSON webhook to that URL on
every *meaningful* machine status change — never on ordinary MCU heartbeats.
This lets an external consumer (such as the Equipment Status Board) maintain
its own activity history and live status without polling.

The webhook fires for these ``event`` values: ``login``, ``logout``,
``unauthorized`` (known user lacking authorization), ``unknown_fob``,
``override_login``, ``oops``, ``unoops``, ``lockout``, ``unlock``, and
``reboot`` (MCU reboot detected).

The request body is the same per-machine object as ``GET /api/machines`` (so
``current_user`` means the same thing) plus three fields:

* ``event`` — the status-change event name (see above).
* ``timestamp`` — epoch seconds when the event fired.
* ``user`` — the user *involved in this event* (the actor), as
  ``{"account_id", "full_name"}`` or ``null``. This differs from
  ``current_user`` for events like ``logout`` and ``unauthorized`` where a user
  acted but is not (or is no longer) logged in.

::

    POST <STATUS_WEBHOOK_URL>
    Content-Type: application/json

    {
      "name": "planer",
      "display_name": "Planer",
      "status": "idle",
      "relay": false,
      "oops": false,
      "locked_out": false,
      "current_user": null,
      "last_checkin": 1720000000.0,
      "last_update": 1720000000.5,
      "event": "logout",
      "timestamp": 1720000000.5,
      "user": {"account_id": "123", "full_name": "Jane Doe"}
    }

Delivery is fire-and-forget so it never blocks the MCU response: each webhook
is sent on a background task that retries with exponential backoff and a
per-attempt timeout, giving up (and logging an error) after a few attempts. No
authentication header is sent. Consumers should treat delivery as best-effort
and reconcile via ``GET /api/machines`` when needed. See
:py:mod:`dm_mac.webhook` for details.

Prometheus Metrics
------------------

``GET /metrics``

Returns Prometheus-compatible metrics in ``text/plain`` format. This endpoint
is not included in the OpenAPI spec as it does not return JSON.

``machine_reset_reason_info`` has one sample per machine with value ``1`` and
a ``reset_reason`` label holding the reset reason most recently reported by
that machine's control unit, or ``unknown`` (see
:ref:`http-api.reset-reason`).

For machines with ``second_relay`` configured, the following additional
metrics are emitted (one sample per machine, with labels ``machine_name``,
``display_name``, and ``second_relay_alias``):

* ``machine_second_relay_state`` — whether the second relay is currently
  energized (0/1)
* ``machine_second_relay_configured`` — always ``1`` for machines with a
  ``second_relay`` block
* ``machine_second_relay_unauth_warn_only`` — the ``unauthorized_warn_only``
  config flag (0/1)
* ``machine_second_relay_always_enabled`` — the ``always_enabled`` config
  flag (0/1)

These metrics are not emitted at all for machines without ``second_relay``,
keeping cardinality minimal.

The ``mac_state_save_timeouts_total`` counter (one sample per machine)
exposes the lifetime count of writes to the per-machine pickle that
exceeded ``STATE_SAVE_TIMEOUT_SEC``. See `State Save Timeout (HTTP 503)`_
above for the firmware-facing behavior.

The ``mac_stale_updates_total`` counter (one sample per machine) exposes
the lifetime count of stale updates that were ignored. See
:ref:`http-api.stale-updates`.

See :py:mod:`dm_mac.views.prometheus` for details on the available metrics.
