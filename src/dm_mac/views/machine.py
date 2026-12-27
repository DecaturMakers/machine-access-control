"""Views related to machine endpoints."""

from logging import Logger
from logging import getLogger
from typing import Any
from typing import Dict
from typing import Optional
from typing import Tuple
from typing import cast

from quart import Blueprint
from quart import Response
from quart import current_app
from quart import jsonify
from quart import request
from quart_schema import document_request
from quart_schema import document_response
from quart_schema import tag

from dm_mac.models.api_schemas import ErrorResponse
from dm_mac.models.api_schemas import MachineUpdateRequest
from dm_mac.models.api_schemas import MachineUpdateResponse
from dm_mac.models.api_schemas import StateSaveTimeoutResponse
from dm_mac.models.api_schemas import SuccessResponse
from dm_mac.models.machine import Machine
from dm_mac.models.machine import MachinesConfig
from dm_mac.models.machine import StateSaveTimeoutError
from dm_mac.models.users import UsersConfig

logger: Logger = getLogger(__name__)

machineapi: Blueprint = Blueprint("machine", __name__, url_prefix="/machine")


@machineapi.route("/update", methods=["POST"])
@tag(["Machine"])
@document_request(MachineUpdateRequest)
@document_response(MachineUpdateResponse, 200)
@document_response(ErrorResponse, 404)
@document_response(ErrorResponse, 500)
@document_response(ErrorResponse, 503)
async def update() -> Tuple[Response, int]:
    """API method to update machine state.

    Accepts POSTed JSON containing the following key/value pairs:

    - ``machine_name`` (string) - name of the machine sending the update
    - ``oops`` (boolean) - whether the oops button is pressed
    - ``rfid_value`` (string) - value of the RFID fob/card that is currently
        present in the machine, or empty string if none present. Note that
        ESPHome strips leading zeroes from this, so inside this method it is
        left-padded with zeroes to a length of 10 characters.
    - ``uptime`` (float) - uptime of the ESP32 (MCU).
    - ``wifi_signal_db`` (float) - WiFi signal strength in dB
    - ``wifi_signal_percent`` (float) - WiFi signal strength in percent
    - ``internal_temperature_c`` (float) - internal temperature of the ESP32 in
        °C.
    - ``amps`` (float; optional) - amperage value from the current clamp
        ammeter, if present, or 0.0 otherwise.
    - ``second_relay_state`` (boolean; optional) - actual state of the second
        relay as known to the MCU.
    - ``reset_reason`` (string; optional) - why the ESP32 (MCU) last reset,
        e.g. ``Reset due to task watchdog``. Sent on every update by firmware
        that supports it; missing or empty means unknown. Logged and sent to
        Slack when a reboot of the MCU is detected.
    - ``boot_id`` (string; optional) - random ID the ESP32 (MCU) generates
        once per boot. A changed value means the MCU rebooted; the same value
        with a lower uptime means a late, out-of-order update, which is
        ignored. Without it, reboots and late updates are told apart by
        uptime alone.
    - ``firmware_version`` (string; optional) - version of the ESP32 (MCU)
        firmware config, i.e. the machine-access-control release it was built
        from. Exposed as a Prometheus metric.
    """
    # EXAMPLE Payloads for ESP without amperage sensor
    #
    # Oops button pressed when no RFID present:
    #   {
    #       'machine_name': 'esp32test',
    #       'oops': True,
    #       'rfid_value': '',
    #       'uptime': 59.29299927,
    #       'wifi_signal_db': -58,
    #       'wifi_signal_percent': 84,
    #       'internal_temperature_c': 53.88888931
    #   }
    #
    # RFID inserted (tag 0014916441):
    #   {
    #       'machine_name': 'esp32test',
    #       'oops': False,
    #       'rfid_value': '14916441',
    #       'uptime': 59.29299927,
    #       'wifi_signal_db': -58,
    #       'wifi_signal_percent': 84,
    #       'internal_temperature_c': 53.88888931
    #   }
    #
    # Oops button pressed when RFID present:
    #   {
    #       'machine_name': 'esp32test',
    #       'oops': True,
    #       'rfid_value': '14916441',
    #       'uptime': 59.29299927,
    #       'wifi_signal_db': -58,
    #       'wifi_signal_percent': 84,
    #       'internal_temperature_c': 53.88888931
    #   }
    #
    # RFID removed:
    #   {
    #       'machine_name': 'esp32test',
    #       'oops': False,
    #       'rfid_value': '',
    #       'uptime': 119.2929993,
    #       'wifi_signal_db': -54,
    #       'wifi_signal_percent': 92,
    #       'internal_temperature_c': 53.88888931
    #   }
    data: Dict[str, Any] = cast(Dict[str, Any], await request.json)  # noqa
    logger.info("UPDATE request: %s", data)
    machine_name: str = data.pop("machine_name")
    mconf: MachinesConfig = current_app.config["MACHINES"]  # noqa
    machine: Optional[Machine] = mconf.machines_by_name.get(machine_name)
    if not machine:
        return jsonify({"error": f"No such machine: {machine_name}"}), 404
    users: UsersConfig = current_app.config["USERS"]  # noqa
    if data.get("rfid_value") == "":
        data["rfid_value"] = None
    try:
        resp = await machine.update(users, **data)
        return jsonify(resp), 200
    except StateSaveTimeoutError as ex:
        logger.error(
            "State save timeout for machine %s; returning 503 to firmware: %s",
            machine_name,
            ex,
        )
        return jsonify({"error": "state save timeout"}), 503
    except Exception as ex:
        logger.error("Error in machine update %s: %s", data, ex, exc_info=True)
        return jsonify({"error": str(ex)}), 500


@machineapi.route("/oops/<machine_name>", methods=["POST", "DELETE"])
@tag(["Machine"])
@document_response(SuccessResponse, 200)
@document_response(ErrorResponse, 404)
@document_response(ErrorResponse, 500)
@document_response(StateSaveTimeoutResponse, 503)
async def oops(machine_name: str) -> Tuple[Response, int]:
    """Set or clear machine Oops state.

    POST to set the machine into Oops (maintenance needed) state.
    DELETE to clear the Oops state.
    """
    method: str = request.method
    logger.warning("%s oops on machine %s", method, machine_name)
    mconf: MachinesConfig = current_app.config["MACHINES"]  # noqa
    machine: Optional[Machine] = mconf.machines_by_name.get(machine_name)
    if not machine:
        return jsonify({"error": f"No such machine: {machine_name}"}), 404
    try:
        if method == "DELETE":
            await machine.unoops()
        else:
            await machine.oops()
        await machine.state.save_cache()
        return jsonify({"success": True}), 200
    except StateSaveTimeoutError as ex:
        # The in-memory state mutation and any Slack notification have
        # already taken effect; only persistence to disk failed. Surface
        # 503 so monitoring catches the disk problem, but include
        # `action_applied: true` so the API caller knows the requested
        # change is live and the next successful save will catch up.
        logger.error(
            "State save timeout in %s oops for machine %s "
            "(action applied in memory; persistence deferred): %s",
            method,
            machine_name,
            ex,
        )
        return (
            jsonify(
                {
                    "error": "state save timeout",
                    "action_applied": True,
                }
            ),
            503,
        )
    except Exception as ex:
        logger.error(
            "Error in %s oops for machine %s: %s",
            method,
            machine_name,
            ex,
            exc_info=True,
        )
        return jsonify({"error": str(ex)}), 500


@machineapi.route("/locked_out/<machine_name>", methods=["POST", "DELETE"])
@tag(["Machine"])
@document_response(SuccessResponse, 200)
@document_response(ErrorResponse, 404)
@document_response(ErrorResponse, 500)
@document_response(StateSaveTimeoutResponse, 503)
async def locked_out(machine_name: str) -> Tuple[Response, int]:
    """Set or clear machine lockout state.

    POST to lock out a machine (prevent all use).
    DELETE to unlock the machine.
    """
    method: str = request.method
    logger.warning("%s lock-out on machine %s", method, machine_name)
    mconf: MachinesConfig = current_app.config["MACHINES"]  # noqa
    machine: Optional[Machine] = mconf.machines_by_name.get(machine_name)
    if not machine:
        return jsonify({"error": f"No such machine: {machine_name}"}), 404
    try:
        if method == "DELETE":
            await machine.unlock()
        else:
            await machine.lockout()
        await machine.state.save_cache()
        return jsonify({"success": True}), 200
    except StateSaveTimeoutError as ex:
        # See oops() above: the in-memory lockout transition has already
        # taken effect; only the pickle write timed out. Signal both via
        # 503 (so monitoring fires) and `action_applied: true` (so the
        # API caller knows the lock/unlock is live).
        logger.error(
            "State save timeout in %s locked_out for machine %s "
            "(action applied in memory; persistence deferred): %s",
            method,
            machine_name,
            ex,
        )
        return (
            jsonify(
                {
                    "error": "state save timeout",
                    "action_applied": True,
                }
            ),
            503,
        )
    except Exception as ex:
        logger.error(
            "Error in %s locked_out for machine %s: %s",
            method,
            machine_name,
            ex,
            exc_info=True,
        )
        return jsonify({"error": str(ex)}), 500
