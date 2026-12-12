"""Tests for telling MCU reboots from stale (late) updates in /machine/update."""

import logging
from pathlib import Path
from typing import Any
from typing import Dict
from typing import Optional
from typing import Tuple
from unittest.mock import AsyncMock
from unittest.mock import call
from unittest.mock import patch

import pytest
from _pytest.logging import LogCaptureFixture
from freezegun import freeze_time
from quart import Quart
from quart import Response
from quart.typing import TestClientProtocol

from dm_mac.models.machine import Machine
from dm_mac.models.machine import MachineState
from dm_mac.models.users import User
from dm_mac.slack_handler import SlackHandler

from .quart_test_helpers import app_and_client

MNAME: str = "hammer"
FOB: str = "0091703745"
#: Wall-clock time the test state was last updated / checked in.
BEFORE: float = 1689477200.0
#: Frozen "now" (2023-07-16 03:14:08 UTC).
NOW: float = 1689477248.0

#: Response for hammer with FOB's user logged in.
LOGGED_IN_RESPONSE: Dict[str, Any] = {
    "relay": True,
    "display": "Welcome,\nPKenneth",
    "oops_led": False,
    "status_led_rgb": [0.0, 1.0, 0.0],
    "status_led_brightness": MachineState.STATUS_LED_BRIGHTNESS,
    "second_relay": False,
}

#: Response for an Oopsed machine.
OOPS_RESPONSE: Dict[str, Any] = {
    "relay": False,
    "display": MachineState.OOPS_DISPLAY_TEXT,
    "oops_led": True,
    "status_led_rgb": [1.0, 0.0, 0.0],
    "status_led_brightness": MachineState.STATUS_LED_BRIGHTNESS,
    "second_relay": False,
}

#: Response for an idle machine with no RFID present.
IDLE_RESPONSE: Dict[str, Any] = {
    "relay": False,
    "display": MachineState.DEFAULT_DISPLAY_TEXT,
    "oops_led": False,
    "status_led_rgb": [0.0, 0.0, 0.0],
    "status_led_brightness": 0.0,
    "second_relay": False,
}

#: Stale updates observed in production on 2026-12-12: (stored uptime, uptime
#: in the late update).
OBSERVED_STALE: list[Tuple[float, float]] = [
    (10061.0, 10027.0),
    (1203.0, 1156.0),
    (274.0, 230.0),
    (277.0, 264.0),
    (151.0, 127.0),
    (1407.0, 1367.0),
    (2754.0, 2729.0),
]

#: Real reboots: (stored uptime, uptime in the first update after boot).
REAL_REBOOTS: list[Tuple[float, float]] = [
    (1728.0, 183.0),  # observed; large drop
    (250.0, 2.0),  # observed; small new uptime
    (1000.0, 59.0),  # small new uptime, drop within the stale window
    (100.0, 3.5),
]

#: Sentinel for "do not send the key at all" (older firmware).
ABSENT: object = object()

#: (stored boot ID, boot ID sent in the update) where at least one side has
#: none, so the uptime heuristic decides.
FALLBACK_CASES: list[Tuple[Optional[str], Any]] = [
    (None, ABSENT),
    (None, None),
    (None, ""),
    (None, "deadbeef"),
    ("1a2b3c4d", ABSENT),
    ("1a2b3c4d", None),
    ("1a2b3c4d", ""),
]


def setup(
    tmp_path: Path, stored_uptime: float, stored_boot_id: Optional[str] = None
) -> Tuple[Quart, TestClientProtocol, Machine, AsyncMock]:
    """Return app, client, machine (with a user logged in) and a Slack mock."""
    app: Quart
    client: TestClientProtocol
    app, client = app_and_client(tmp_path)
    slack: AsyncMock = AsyncMock(spec_set=SlackHandler)
    app.config.update({"SLACK_HANDLER": slack})
    m: Machine = app.config["MACHINES"].machines_by_name[MNAME]
    m.state.uptime = stored_uptime
    m.state.boot_id = stored_boot_id
    m.state.last_update = BEFORE
    m.state.last_checkin = BEFORE
    m.state.relay_desired_state = True
    m.state.rfid_present_since = BEFORE
    m.state.rfid_value = FOB
    m.state.current_user = app.config["USERS"].users_by_fob[FOB]
    m.state.status_led_rgb = (0.0, 1.0, 0.0)
    m.state.status_led_brightness = MachineState.STATUS_LED_BRIGHTNESS
    m.state.display_text = "Welcome,\nPKenneth"
    m.state.current_amps = 7.5
    m.state.wifi_signal_db = -60
    m.state.wifi_signal_percent = 80
    m.state.internal_temperature_c = 40.0
    m.state.reset_reason = "Reset due to power-on event"
    return app, client, m, slack


async def post(
    client: TestClientProtocol,
    uptime: float,
    boot_id: Any = ABSENT,
    rfid_value: str = "",
    oops: bool = False,
) -> Response:
    """POST an update. By default it has no RFID, like one sent before login."""
    data: Dict[str, Any] = {
        "machine_name": MNAME,
        "oops": oops,
        "rfid_value": rfid_value,
        "uptime": uptime,
        "wifi_signal_db": -54,
        "wifi_signal_percent": 92,
        "internal_temperature_c": 53.89,
        "amps": 0.0,
        "second_relay_state": False,
        "reset_reason": "Reset due to task watchdog",
    }
    if boot_id is not ABSENT:
        data["boot_id"] = boot_id
    response: Response = await client.post("/api/machine/update", json=data)
    return response


def stored_state(m: Machine) -> MachineState:
    """Return the machine's state as re-read from disk."""
    with patch.dict("os.environ", {"MACHINE_STATE_DIR": m.state._state_dir}):
        return MachineState(m)


def assert_unchanged_session(
    m: Machine, stored_uptime: float, stored_boot_id: Optional[str] = None
) -> MachineState:
    """Assert the persisted state is the logged-in session, untouched."""
    ms: MachineState = stored_state(m)
    assert ms.current_user is not None
    assert ms.current_user.account_id == m.state.current_user.account_id  # type: ignore
    assert ms.rfid_value == FOB
    assert ms.rfid_present_since == BEFORE
    assert ms.relay_desired_state is True
    assert ms.is_oopsed is False
    assert ms.display_text == "Welcome,\nPKenneth"
    assert ms.uptime == stored_uptime
    assert ms.boot_id == stored_boot_id
    assert ms.current_amps == 7.5
    assert ms.wifi_signal_db == -60
    assert ms.wifi_signal_percent == 80
    assert ms.internal_temperature_c == 40.0
    assert ms.reset_reason == "Reset due to power-on event"
    assert ms.reset_reason_pending is False
    assert ms.last_update == BEFORE
    assert ms.last_checkin == NOW
    assert ms.stale_updates == 1
    return ms


def assert_rebooted(m: Machine, slack: AsyncMock, new_uptime: float) -> None:
    """Assert the update was handled as a reboot."""
    # The reboot is reported first; the RFID handling of the same update
    # (here, the fob is gone) may post more.
    assert slack.mock_calls[0] == call.admin_log(
        "Machine hammer has rebooted (reset reason: Reset due to task watchdog)."
    )
    ms: MachineState = stored_state(m)
    assert ms.current_user is None
    assert ms.relay_desired_state is False
    assert ms.rfid_value is None
    assert ms.uptime == new_uptime
    assert ms.reset_reason == "Reset due to task watchdog"
    assert ms.stale_updates == 0


@freeze_time("2023-07-16 03:14:08", tz_offset=0)
class TestStaleWithoutBootId:
    """Late updates from firmware that does not send a boot ID."""

    @pytest.mark.parametrize("stored,late", OBSERVED_STALE)
    async def test_observed_stale_update_keeps_session(
        self, tmp_path: Path, caplog: LogCaptureFixture, stored: float, late: float
    ) -> None:
        """A late update with a slightly lower uptime changes nothing.

        It must not log the user out, turn the relay off, post to Slack, or
        apply any of its values, but it still gets the current state back.
        """
        _, client, m, slack = setup(tmp_path, stored)
        with caplog.at_level(logging.WARNING):
            response: Response = await post(client, late, rfid_value=FOB)
        assert response.status_code == 200
        assert await response.json == LOGGED_IN_RESPONSE
        assert slack.mock_calls == []
        assert_unchanged_session(m, stored)
        warnings = [
            r.getMessage()
            for r in caplog.records
            if r.name == "dm_mac.models.machine" and r.levelno == logging.WARNING
        ]
        assert warnings == [
            f"Ignoring stale update from machine hammer: uptime of {late} is "
            f"less than last uptime of {stored} (boot ID None, stored boot ID "
            "None), so this update was sent before the last one and arrived "
            "late"
        ]
        assert not [r for r in caplog.records if r.name == "AUTH"]

    async def test_heuristic_stale_with_oops_is_reboot_and_oops(
        self, tmp_path: Path
    ) -> None:
        """By uptime alone, an update with Oops pressed is never stale."""
        _, client, m, slack = setup(tmp_path, 1203.0)
        response: Response = await post(client, 1156.0, rfid_value=FOB, oops=True)
        assert response.status_code == 200
        assert await response.json == OOPS_RESPONSE
        assert slack.mock_calls[0] == call.admin_log(
            "Machine hammer has rebooted (reset reason: Reset due to task watchdog)."
        )
        ms: MachineState = stored_state(m)
        assert ms.is_oopsed is True
        assert ms.relay_desired_state is False
        assert ms.current_user is None
        assert ms.uptime == 1156.0
        assert ms.stale_updates == 0

    @pytest.mark.parametrize("rfid_value", ["", "8114346998"])
    async def test_heuristic_stale_with_other_rfid_is_reboot(
        self, tmp_path: Path, rfid_value: str
    ) -> None:
        """A small uptime drop with a different or no fob is a reboot.

        A real reboot whose first successful POST came late (uptime >= 60 s,
        within the stale window) must not keep the old session going.
        """
        app, client, m, slack = setup(tmp_path, 1203.0)
        old_user: User = app.config["USERS"].users_by_fob[FOB]
        response: Response = await post(client, 1156.0, rfid_value=rfid_value)
        assert response.status_code == 200
        assert slack.mock_calls[0] == call.admin_log(
            "Machine hammer has rebooted (reset reason: Reset due to task watchdog)."
        )
        ms: MachineState = stored_state(m)
        assert ms.uptime == 1156.0
        assert ms.stale_updates == 0
        if rfid_value == "":
            assert await response.json == IDLE_RESPONSE
            assert ms.current_user is None
            assert ms.relay_desired_state is False
            assert ms.rfid_value is None
        else:
            # The old session is over; the other fob is handled as a new
            # insert (whatever that user is authorized for).
            assert ms.rfid_value == rfid_value
            assert ms.current_user is None or (
                ms.current_user.account_id != old_user.account_id
            )

    async def test_following_fresh_update_applies(self, tmp_path: Path) -> None:
        """After a stale update, the next in-order update applies normally."""
        _, client, m, slack = setup(tmp_path, 1203.0)
        await post(client, 1156.0, rfid_value=FOB)
        response: Response = await post(client, 1213.0, rfid_value=FOB)
        assert response.status_code == 200
        assert await response.json == LOGGED_IN_RESPONSE
        assert slack.mock_calls == []
        ms: MachineState = stored_state(m)
        assert ms.current_user is not None
        assert ms.uptime == 1213.0
        assert ms.wifi_signal_db == -54
        assert ms.stale_updates == 1

    @pytest.mark.parametrize("stored,new", REAL_REBOOTS)
    async def test_real_reboot_detected(
        self, tmp_path: Path, stored: float, new: float
    ) -> None:
        """A large drop or a small new uptime is still a reboot."""
        _, client, m, slack = setup(tmp_path, stored)
        response: Response = await post(client, new)
        assert response.status_code == 200
        assert await response.json == IDLE_RESPONSE
        assert_rebooted(m, slack, new)


@freeze_time("2023-07-16 03:14:08", tz_offset=0)
class TestBootId:
    """Updates from firmware that sends a per-boot ID."""

    async def test_changed_boot_id_with_higher_uptime_is_reboot(
        self, tmp_path: Path, caplog: LogCaptureFixture
    ) -> None:
        """The missed-reboot case: stored uptime 93 was stale, new boot at 119."""
        _, client, m, slack = setup(tmp_path, 93.0, "1a2b3c4d")
        with caplog.at_level(logging.WARNING):
            response: Response = await post(client, 119.0, "deadbeef")
        assert response.status_code == 200
        assert await response.json == IDLE_RESPONSE
        assert_rebooted(m, slack, 119.0)
        assert stored_state(m).boot_id == "deadbeef"
        assert (
            "Boot ID changed from 1a2b3c4d to deadbeef (uptime 119.0, last "
            "uptime 93.0); machine control unit has rebooted (reset reason: "
            "Reset due to task watchdog)"
        ) in [r.getMessage() for r in caplog.records]

    async def test_same_boot_id_lower_uptime_is_stale(self, tmp_path: Path) -> None:
        """Same boot ID with a lower uptime is stale, even for a large drop.

        By uptime alone, 1728 -> 183 would be a reboot.
        """
        _, client, m, slack = setup(tmp_path, 1728.0, "1a2b3c4d")
        response: Response = await post(client, 183.0, "1a2b3c4d")
        assert response.status_code == 200
        assert await response.json == LOGGED_IN_RESPONSE
        assert slack.mock_calls == []
        assert_unchanged_session(m, 1728.0, "1a2b3c4d")

    @pytest.mark.parametrize("rfid_value", ["", FOB, "8114346998"])
    async def test_same_boot_id_stale_ignores_rfid(
        self, tmp_path: Path, rfid_value: str
    ) -> None:
        """With a matching boot ID the stale verdict does not depend on RFID."""
        _, client, m, slack = setup(tmp_path, 1203.0, "1a2b3c4d")
        response: Response = await post(
            client, 1156.0, "1a2b3c4d", rfid_value=rfid_value
        )
        assert response.status_code == 200
        assert await response.json == LOGGED_IN_RESPONSE
        assert slack.mock_calls == []
        assert_unchanged_session(m, 1203.0, "1a2b3c4d")

    async def test_stale_oops_is_honored(self, tmp_path: Path) -> None:
        """A stale update (same boot ID) with Oops pressed still Oopses.

        Oops is an edge event whose POST can arrive late; nothing else from
        the stale update is applied.
        """
        _, client, m, slack = setup(tmp_path, 1203.0, "1a2b3c4d")
        response: Response = await post(
            client, 1156.0, "1a2b3c4d", rfid_value=FOB, oops=True
        )
        assert response.status_code == 200
        assert await response.json == OOPS_RESPONSE
        assert "has rebooted" not in str(slack.mock_calls)
        assert slack.log_oops.await_count == 1
        ms: MachineState = stored_state(m)
        assert ms.is_oopsed is True
        assert ms.relay_desired_state is False
        assert ms.current_user is None
        assert ms.uptime == 1203.0
        assert ms.boot_id == "1a2b3c4d"
        assert ms.wifi_signal_db == -60
        assert ms.current_amps == 7.5
        assert ms.reset_reason == "Reset due to power-on event"
        assert ms.last_checkin == NOW
        assert ms.stale_updates == 1

    async def test_reboot_records_previous_boot_id(self, tmp_path: Path) -> None:
        """A boot ID change stores the old ID as the previous boot's."""
        _, client, m, _ = setup(tmp_path, 1203.0, "1a2b3c4d")
        await post(client, 3.0, "deadbeef")
        ms: MachineState = stored_state(m)
        assert ms.boot_id == "deadbeef"
        assert ms.previous_boot_id == "1a2b3c4d"

    async def test_late_update_from_previous_boot_is_stale(
        self, tmp_path: Path
    ) -> None:
        """An update with the previous boot's ID, arriving after the reboot.

        It must not be taken as another reboot, nor revert the boot ID or
        uptime.
        """
        app, client, m, slack = setup(tmp_path, 30.0, "deadbeef")
        m.state.previous_boot_id = "1a2b3c4d"
        response: Response = await post(client, 1250.0, "1a2b3c4d", rfid_value="")
        assert response.status_code == 200
        assert await response.json == LOGGED_IN_RESPONSE
        assert slack.mock_calls == []
        ms: MachineState = assert_unchanged_session(m, 30.0, "deadbeef")
        assert ms.previous_boot_id == "1a2b3c4d"

    async def test_late_oops_from_previous_boot_is_honored(
        self, tmp_path: Path
    ) -> None:
        """An Oops from the previous boot, arriving late, still Oopses."""
        _, client, m, slack = setup(tmp_path, 30.0, "deadbeef")
        m.state.previous_boot_id = "1a2b3c4d"
        response: Response = await post(
            client, 1250.0, "1a2b3c4d", rfid_value=FOB, oops=True
        )
        assert response.status_code == 200
        assert await response.json == OOPS_RESPONSE
        assert "has rebooted" not in str(slack.mock_calls)
        ms: MachineState = stored_state(m)
        assert ms.is_oopsed is True
        assert ms.relay_desired_state is False
        assert ms.uptime == 30.0
        assert ms.boot_id == "deadbeef"
        assert ms.stale_updates == 1

    async def test_same_boot_id_higher_uptime_applies(self, tmp_path: Path) -> None:
        """Same boot ID with a higher uptime is a normal update."""
        _, client, m, slack = setup(tmp_path, 1728.0, "1a2b3c4d")
        response: Response = await post(client, 1738.0, "1a2b3c4d", rfid_value=FOB)
        assert response.status_code == 200
        assert await response.json == LOGGED_IN_RESPONSE
        assert slack.mock_calls == []
        ms: MachineState = stored_state(m)
        assert ms.uptime == 1738.0
        assert ms.boot_id == "1a2b3c4d"
        assert ms.stale_updates == 0

    @pytest.mark.parametrize("stored_boot_id,sent_boot_id", FALLBACK_CASES)
    async def test_fallback_stale(
        self, tmp_path: Path, stored_boot_id: Optional[str], sent_boot_id: Any
    ) -> None:
        """Without a boot ID on both sides, uptime decides: this one is stale."""
        _, client, m, slack = setup(tmp_path, 1203.0, stored_boot_id)
        response: Response = await post(client, 1156.0, sent_boot_id, rfid_value=FOB)
        assert response.status_code == 200
        assert await response.json == LOGGED_IN_RESPONSE
        assert slack.mock_calls == []
        assert_unchanged_session(m, 1203.0, stored_boot_id)

    @pytest.mark.parametrize("stored_boot_id,sent_boot_id", FALLBACK_CASES)
    async def test_fallback_reboot(
        self, tmp_path: Path, stored_boot_id: Optional[str], sent_boot_id: Any
    ) -> None:
        """Without a boot ID on both sides, uptime decides: this is a reboot."""
        _, client, m, slack = setup(tmp_path, 250.0, stored_boot_id)
        response: Response = await post(client, 2.0, sent_boot_id)
        assert response.status_code == 200
        assert await response.json == IDLE_RESPONSE
        assert_rebooted(m, slack, 2.0)
        expected: Optional[str] = "deadbeef" if sent_boot_id == "deadbeef" else None
        assert stored_state(m).boot_id == expected

    async def test_first_boot_id_is_stored(self, tmp_path: Path) -> None:
        """A unit's first update with a boot ID stores it, no reboot."""
        _, client, m, slack = setup(tmp_path, 1203.0)
        response: Response = await post(client, 1213.0, " deadbeef ", rfid_value=FOB)
        assert response.status_code == 200
        assert await response.json == LOGGED_IN_RESPONSE
        assert slack.mock_calls == []
        assert stored_state(m).boot_id == "deadbeef"
