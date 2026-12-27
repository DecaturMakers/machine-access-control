"""Test the optional firmware_version field of /api/machine/update."""

from pathlib import Path
from typing import Any
from typing import Dict
from unittest.mock import patch

import pytest
from quart import Quart
from quart import Response
from quart.typing import TestClientProtocol

from dm_mac.models.machine import FIRMWARE_VERSION_MAX_LEN
from dm_mac.models.machine import Machine
from dm_mac.models.machine import MachineState

from .quart_test_helpers import app_and_client


async def test_firmware_version(tmp_path: Path) -> None:
    """Test that it is stored, persisted, and cleared by older firmware."""
    app: Quart
    client: TestClientProtocol
    app, client = app_and_client(tmp_path)
    m: Machine = app.config["MACHINES"].machines_by_name["metal-mill"]
    data: Dict[str, Any] = {
        "machine_name": "metal-mill",
        "oops": False,
        "rfid_value": "",
        "uptime": 100.0,
        "firmware_version": "0.19.0",
    }
    response: Response = await client.post("/api/machine/update", json=data)
    assert response.status_code == 200
    assert m.state.firmware_version == "0.19.0"
    with patch.dict("os.environ", {"MACHINE_STATE_DIR": m.state._state_dir}):
        assert MachineState(m).firmware_version == "0.19.0"
    del data["firmware_version"]
    data["uptime"] = 110.0
    response = await client.post("/api/machine/update", json=data)
    assert response.status_code == 200
    assert m.state.firmware_version is None


@pytest.mark.parametrize(
    "value,expected",
    [
        (0.19, "unknown"),
        (True, "unknown"),
        ({"a": 1}, "unknown"),
        ("", "unknown"),
        ("x" * 500, "x" * FIRMWARE_VERSION_MAX_LEN),
    ],
)
async def test_malformed_firmware_version(
    tmp_path: Path, value: Any, expected: str
) -> None:
    """Test that a malformed version breaks neither the update nor /metrics."""
    client: TestClientProtocol
    _, client = app_and_client(tmp_path)
    response: Response = await client.post(
        "/api/machine/update",
        json={
            "machine_name": "metal-mill",
            "oops": False,
            "rfid_value": "",
            "uptime": 100.0,
            "firmware_version": value,
        },
    )
    assert response.status_code == 200
    response = await client.get("/metrics")
    assert response.status_code == 200
    assert (
        'machine_firmware_info{display_name="Metal Mill",'
        f'machine_name="metal-mill",version="{expected}"}} 1.0'
    ) in await response.get_data(True)
