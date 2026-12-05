"""Tests for the MCU reset reason in /machine/update."""

import logging
from pathlib import Path
from typing import Any
from typing import Dict
from typing import List
from typing import Tuple
from unittest.mock import AsyncMock
from unittest.mock import call
from unittest.mock import patch

import pytest
from _pytest.logging import LogCaptureFixture
from quart import Quart
from quart import Response
from quart.typing import TestClientProtocol

from dm_mac.models.machine import RESET_REASON_MAX_LEN
from dm_mac.models.machine import Machine
from dm_mac.models.machine import MachineState
from dm_mac.slack_handler import SlackHandler

from .quart_test_helpers import app_and_client

MNAME: str = "hammer"

#: Response for an idle machine with no RFID present.
IDLE_RESPONSE: Dict[str, Any] = {
    "relay": False,
    "display": MachineState.DEFAULT_DISPLAY_TEXT,
    "oops_led": False,
    "status_led_rgb": [0.0, 0.0, 0.0],
    "status_led_brightness": 0.0,
    "second_relay": False,
}

#: Sentinel for "do not send the reset_reason key at all" (older firmware).
ABSENT: object = object()


def setup(
    tmp_path: Path, with_slack: bool = True
) -> Tuple[Quart, TestClientProtocol, Machine, AsyncMock]:
    """Return app, client, the test machine (uptime 1000) and a Slack mock."""
    app: Quart
    client: TestClientProtocol
    app, client = app_and_client(tmp_path)
    slack: AsyncMock = AsyncMock(spec_set=SlackHandler)
    if with_slack:
        app.config.update({"SLACK_HANDLER": slack})
    m: Machine = app.config["MACHINES"].machines_by_name[MNAME]
    m.state.uptime = 1000.0
    return app, client, m, slack


async def post(
    client: TestClientProtocol, uptime: float, reset_reason: Any = ABSENT
) -> Response:
    """POST an idle (no RFID, no oops) update, optionally with a reset reason."""
    data: Dict[str, Any] = {
        "machine_name": MNAME,
        "oops": False,
        "rfid_value": "",
        "uptime": uptime,
        "wifi_signal_db": -54,
        "wifi_signal_percent": 92,
        "internal_temperature_c": 53.89,
    }
    if reset_reason is not ABSENT:
        data["reset_reason"] = reset_reason
    response: Response = await client.post("/api/machine/update", json=data)
    return response


def reason_messages(caplog: LogCaptureFixture) -> List[Tuple[str, str]]:
    """Return (logger name, message) for records about reboots/reset reasons.

    Matches on "rebooted" and not "reboot": debug messages include the state
    file path, which contains the name of the running test.
    """
    return [
        (r.name, r.getMessage())
        for r in caplog.records
        if r.name in ("AUTH", "dm_mac.models.machine")
        and ("rebooted" in r.getMessage() or "reset reason" in r.getMessage())
    ]


def stored_state(m: Machine) -> MachineState:
    """Return the machine's state as re-read from disk."""
    with patch.dict("os.environ", {"MACHINE_STATE_DIR": m.state._state_dir}):
        return MachineState(m)


class TestNoReboot:
    """Updates that carry a reset reason but do not reveal a reboot."""

    async def test_reason_accepted_and_stored(
        self, tmp_path: Path, caplog: LogCaptureFixture
    ) -> None:
        """Test that the field is accepted, stored, and not reported."""
        _, client, m, slack = setup(tmp_path)
        with caplog.at_level(logging.DEBUG):
            response: Response = await post(
                client, 1010.0, "Reset due to power-on event"
            )
        assert response.status_code == 200
        assert await response.json == IDLE_RESPONSE
        assert reason_messages(caplog) == []
        assert slack.mock_calls == []
        ms: MachineState = stored_state(m)
        assert ms.reset_reason == "Reset due to power-on event"
        assert ms.reset_reason_pending is False
        assert ms.uptime == 1010.0

    async def test_absent_keeps_stored_reason(self, tmp_path: Path) -> None:
        """Test that an update without the field leaves the stored reason."""
        _, client, m, slack = setup(tmp_path)
        m.state.reset_reason = "Reset due to power-on event"
        response: Response = await post(client, 1010.0)
        assert response.status_code == 200
        assert await response.json == IDLE_RESPONSE
        assert slack.mock_calls == []
        assert stored_state(m).reset_reason == "Reset due to power-on event"

    @pytest.mark.parametrize("value", ["", "   ", None, 5, True, ["a"], {"a": "b"}])
    async def test_unusable_value_is_accepted(self, tmp_path: Path, value: Any) -> None:
        """Test that empty or non-string values are accepted and ignored."""
        _, client, m, slack = setup(tmp_path)
        m.state.reset_reason = "Reset due to power-on event"
        response: Response = await post(client, 1010.0, value)
        assert response.status_code == 200
        assert await response.json == IDLE_RESPONSE
        assert slack.mock_calls == []
        assert stored_state(m).reset_reason == "Reset due to power-on event"

    async def test_long_value_is_truncated(self, tmp_path: Path) -> None:
        """Test that an over-long reason is accepted and truncated."""
        _, client, m, _ = setup(tmp_path)
        response: Response = await post(client, 1010.0, "x" * 500)
        assert response.status_code == 200
        assert stored_state(m).reset_reason == "x" * RESET_REASON_MAX_LEN


class TestReboot:
    """Updates that reveal a reboot (uptime went down)."""

    async def test_reason_present(
        self, tmp_path: Path, caplog: LogCaptureFixture
    ) -> None:
        """Test that the reason is in both log lines and the Slack message."""
        _, client, m, slack = setup(tmp_path)
        with caplog.at_level(logging.DEBUG):
            response: Response = await post(client, 3.5, "Reset due to task watchdog")
        assert response.status_code == 200
        assert await response.json == IDLE_RESPONSE
        assert reason_messages(caplog) == [
            (
                "dm_mac.models.machine",
                "Uptime of 3.5 is less than last uptime of 1000.0; machine "
                "control unit has rebooted (reset reason: Reset due to task "
                "watchdog)",
            ),
            (
                "AUTH",
                "Machine hammer rebooted (reset reason: Reset due to task "
                "watchdog); resetting relay and RFID state",
            ),
        ]
        assert slack.mock_calls == [
            call.admin_log(
                "Machine hammer has rebooted (reset reason: Reset due to task "
                "watchdog)."
            )
        ]
        ms: MachineState = stored_state(m)
        assert ms.reset_reason == "Reset due to task watchdog"
        assert ms.reset_reason_pending is False
        assert ms.uptime == 3.5

    async def test_reason_present_without_slack(
        self, tmp_path: Path, caplog: LogCaptureFixture
    ) -> None:
        """Test that the reason is logged when Slack is not configured."""
        _, client, m, _ = setup(tmp_path, with_slack=False)
        with caplog.at_level(logging.DEBUG):
            response: Response = await post(client, 3.5, "Reset due to task watchdog")
        assert response.status_code == 200
        assert [x[0] for x in reason_messages(caplog)] == [
            "dm_mac.models.machine",
            "AUTH",
        ]
        assert all(
            "(reset reason: Reset due to task watchdog)" in x[1]
            for x in reason_messages(caplog)
        )
        assert stored_state(m).reset_reason == "Reset due to task watchdog"

    @pytest.mark.parametrize("value", [ABSENT, "", "  ", None, 12])
    async def test_reason_unknown(
        self, tmp_path: Path, caplog: LogCaptureFixture, value: Any
    ) -> None:
        """Test older firmware (no field) and unusable values say unknown.

        A reason stored before the reboot must not be reported for it.
        """
        _, client, m, slack = setup(tmp_path)
        m.state.reset_reason = "Reset due to power-on event"
        with caplog.at_level(logging.DEBUG):
            response: Response = await post(client, 3.5, value)
        assert response.status_code == 200
        assert await response.json == IDLE_RESPONSE
        assert reason_messages(caplog) == [
            (
                "dm_mac.models.machine",
                "Uptime of 3.5 is less than last uptime of 1000.0; machine "
                "control unit has rebooted (reset reason: unknown)",
            ),
            (
                "AUTH",
                "Machine hammer rebooted (reset reason: unknown); resetting "
                "relay and RFID state",
            ),
        ]
        assert slack.mock_calls == [
            call.admin_log("Machine hammer has rebooted (reset reason: unknown).")
        ]
        ms: MachineState = stored_state(m)
        assert ms.reset_reason is None
        assert ms.reset_reason_pending is True


class TestLateReason:
    """A reboot detected without a reason, with the reason arriving later."""

    async def test_reported_once(
        self, tmp_path: Path, caplog: LogCaptureFixture
    ) -> None:
        """Test that the late reason is logged and sent to Slack exactly once."""
        _, client, m, slack = setup(tmp_path)
        assert (await post(client, 3.5, "")).status_code == 200
        # still nothing to report
        assert (await post(client, 13.5, "")).status_code == 200
        slack.reset_mock()
        caplog.clear()
        with caplog.at_level(logging.DEBUG):
            response: Response = await post(client, 23.5, "Reset due to task watchdog")
            assert response.status_code == 200
            assert await response.json == IDLE_RESPONSE
            # repeated on every later heartbeat; must not be reported again
            assert (
                await post(client, 33.5, "Reset due to task watchdog")
            ).status_code == 200
        assert reason_messages(caplog) == [
            (
                "dm_mac.models.machine",
                "Machine hammer reported reset reason for last reboot: Reset "
                "due to task watchdog",
            )
        ]
        assert slack.mock_calls == [
            call.admin_log(
                "Machine hammer reset reason for last reboot: Reset due to "
                "task watchdog."
            )
        ]
        ms: MachineState = stored_state(m)
        assert ms.reset_reason == "Reset due to task watchdog"
        assert ms.reset_reason_pending is False

    async def test_reported_without_slack(
        self, tmp_path: Path, caplog: LogCaptureFixture
    ) -> None:
        """Test that the late reason is logged when Slack is not configured."""
        _, client, m, _ = setup(tmp_path, with_slack=False)
        assert (await post(client, 3.5)).status_code == 200
        caplog.clear()
        with caplog.at_level(logging.DEBUG):
            response: Response = await post(client, 13.5, "Reset due to task watchdog")
        assert response.status_code == 200
        assert reason_messages(caplog) == [
            (
                "dm_mac.models.machine",
                "Machine hammer reported reset reason for last reboot: Reset "
                "due to task watchdog",
            )
        ]
        assert stored_state(m).reset_reason_pending is False

    async def test_not_reported_when_reboot_had_reason(
        self, tmp_path: Path, caplog: LogCaptureFixture
    ) -> None:
        """Test no follow-up when the reboot was reported with its reason."""
        _, client, _, slack = setup(tmp_path)
        assert (
            await post(client, 3.5, "Reset due to task watchdog")
        ).status_code == 200
        slack.reset_mock()
        caplog.clear()
        with caplog.at_level(logging.DEBUG):
            assert (
                await post(client, 13.5, "Reset due to task watchdog")
            ).status_code == 200
        assert reason_messages(caplog) == []
        assert slack.mock_calls == []

    async def test_second_reboot_supersedes_pending(self, tmp_path: Path) -> None:
        """Test that a new reboot with a reason clears a pending late reason."""
        _, client, m, slack = setup(tmp_path)
        assert (await post(client, 500.0)).status_code == 200
        assert (await post(client, 3.5, "Reset due to power-on event")).status_code == (
            200
        )
        assert (
            await post(client, 13.5, "Reset due to power-on event")
        ).status_code == (200)
        assert slack.mock_calls == [
            call.admin_log("Machine hammer has rebooted (reset reason: unknown)."),
            call.admin_log(
                "Machine hammer has rebooted (reset reason: Reset due to "
                "power-on event)."
            ),
        ]
        assert stored_state(m).reset_reason_pending is False
