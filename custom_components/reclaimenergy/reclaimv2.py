"""Reclaim Energy V2 Heat Pump Hot Water System Controller."""

import asyncio
from datetime import datetime
import json
import logging
import ssl
from typing import Any

import aiomqtt
import boto3
import botocore

from .codes import ERROR_CODES, FAULT_FLAGS_1, FAULT_FLAGS_2, NO_ERROR

AWS_REGION_NAME = "ap-southeast-2"
AWS_IDENTITY_POOL = "ap-southeast-2:e04c5d62-0c40-4eac-a343-27d5f76c4920"
AWS_HOSTNAME = "a254daig9zo2wn-ats.iot.ap-southeast-2.amazonaws.com"
AWS_PORT = 8883

_LOGGER = logging.getLogger(__name__)


def validate_unique_id(id: str) -> bool:
    """Validate the Reclaim unit unique ID."""

    # id is a 17 characters long integer
    if not id.isnumeric() or len(id) != 17:
        return False

    # convert to hex string
    hexstr = f"{int(id):#016x}"[2:]

    # build the lookup table used by the checksum
    lut = []
    key = 47
    for x in range(256):
        i = x
        for _y in range(8):
            j = i & 128
            i <<= 1
            if j != 0:
                i ^= key
        lut.append(i & 255)

    # calculate the checksum
    cksum = 0
    for x in range(len(hexstr) - 2):
        cksum = lut[(cksum ^ ord(hexstr[x])) & 255]

    return int(hexstr[-2:], 16) == cksum


def obtain_aws_keys() -> tuple:
    """Authenticate to AWS and obtain iot certs for mqtt."""

    try:
        cognito = boto3.client("cognito-identity", region_name=AWS_REGION_NAME)

        # obtain identity from pool
        identity = cognito.get_id(IdentityPoolId=AWS_IDENTITY_POOL)["IdentityId"]

        # obtain api creds
        creds = cognito.get_credentials_for_identity(IdentityId=identity)["Credentials"]

        # get certs for aws-iot core mqtt
        iot = boto3.client(
            "iot",
            region_name=AWS_REGION_NAME,
            aws_access_key_id=creds["AccessKeyId"],
            aws_secret_access_key=creds["SecretKey"],
            aws_session_token=creds["SessionToken"],
        )
        keys = iot.create_keys_and_certificate(setAsActive=True)

        # attach to pswpolicy
        iot.attach_policy(policyName="pswpolicy", target=keys["certificateArn"])

        cert = keys["certificatePem"]
        key = keys["keyPair"]["PrivateKey"]
    except botocore.exceptions.ClientError:
        return None
    else:
        return (identity, cert, key)


class ReclaimError(Exception):
    """A command could not be sent to the controller."""


def ushort(x: int):
    """Convert python int to it's unsigned short value."""
    return x - 65536 if x & 0x8000 else x


def hours(x: int) -> int:
    """Hour values are held in the high byte."""
    return x >> 8


def option(options: list[str], index: int) -> str:
    """Look up an option, without a low index wrapping round to the last ones."""
    if index < 0:
        raise IndexError(index)
    return options[index]


def half(x: int) -> float:
    """Temperatures are held in half degrees."""
    return x / 2


class ReclaimState:
    """Represents the current system state."""

    modes = [
        "Mode 1: 24H",
        "Mode 2: Off-Peak 1",
        "Mode 3: Off-Peak 2",
        "Mode 4: PV Connectivity",
        "Mode 5: User Timers",
        "Mode 6: User Timers & Temperature",
        "Mode 7: PV Default Timer",
        "Mode 8: Holiday Mode",
    ]

    days = ["Sun", "Mon", "Tue", "Wed", "Thurs", "Fri", "Sat"]

    run_reasons = {
        # sent as soon as a run ends, while the water pump is still slowing down
        0: "Off",
        1: "On",
        2: "Boost On",
        3: "On (Legionella)",
        4: "Purging",
        5: "On (Inactive)",
        6: "Boost On (Inactive)",
        7: "On (Legionella, Inactive)",
        8: "Purging (Inactive)",
    }

    # order of the tank types in the app
    tank_models = dict(
        enumerate(
            [
                "None",
                "APS160TH",
                "APS250TH",
                "APS315SH",
                "APS315TH",
                "APS400TH",
                "EWA-250HPT",
                "EWA-315HPT",
                "RE160AGLH",
                "RE250AGLH",
                "RE315AGLH",
                "RE400AGLH",
                "TS300",
                "Other",
            ]
        )
    )

    # order of the locations in the app
    locations = dict(
        enumerate(["ACT", "NSW", "NT", "QLD", "SA", "TAS", "VIC", "WA", "NZ"])
    )

    modbus_map = {
        "mode": (
            40964,
            lambda x: option(ReclaimState.modes, x - 2),
            lambda x: ReclaimState.modes.index(x) + 2,
        ),
        "run_reason": (240, None, None),
        "pump": (200, None, None),
        "case": (50, lambda x: ushort(x) / 2, None),
        "water": (79, lambda x: ushort(x) / 2, None),
        "outlet": (213, ushort, None),
        "inlet": (214, ushort, None),
        "discharge": (215, ushort, None),
        "suction": (216, ushort, None),
        "evaporator": (217, ushort, None),
        "ambient": (218, ushort, None),
        "compspeed": (219, None, None),
        "waterspeed": (220, None, None),
        "fanspeed": (221, None, None),
        "power": (225, None, None),
        "current": (226, lambda x: x / 1000, None),
        "hours": (222, None, None),
        "starts": (223, None, None),
        "boost": (40990, bool, int),
        "fault_flags_1": (48, None, None),
        "fault_flags_2": (49, None, None),
        "pv_input": (83, None, None),
        "wifi_signal": (149, lambda x: ushort(x), None),
        "wifi_channel": (150, lambda x: x >> 8, None),
        "error_code": (202, None, None),
        **{f"error_history_{i}": (202 + i, None, None) for i in range(1, 9)},
        "hardware_version": (17, lambda x: f"{x >> 8}.{x & 0xFF}", None),
        "tank_model": (41010, lambda x: ReclaimState.tank_models.get(x, "Unknown"), None),
        "default_on_temp": (40962, half, None),
        "default_off_temp": (40963, half, None),
        "auto_time": (65302, lambda x: "On" if x else "Off", None),
        "location": (65303, lambda x: ReclaimState.locations.get(x, "Other"), None),
        "auto_dst": (65304, lambda x: "On" if x else "Off", None),
        "cycle_duration": (242, hours, None),
        "cycle_on_temp": (243, half, None),
        "cycle_off_temp": (244, half, None),
        "mode2_start": (40965, hours, None),
        "mode2_duration": (40966, hours, None),
        "mode3_start": (40967, hours, None),
        "mode3_duration": (40968, hours, None),
        "mode4_start": (40969, hours, None),
        "mode4_duration": (40970, hours, None),
        "boost_duration": (40982, hours, None),
        "mode8_duration": (41002, hours, None),
        "mode8_on_temp": (41003, half, None),
        "mode8_off_temp": (41004, half, None),
        "clock_year": (65296, None, None),
        "clock_month": (65297, None, None),
        "clock_day": (65298, None, None),
        "clock_hour": (65299, None, None),
        "clock_minute": (65300, None, None),
        "clock_second": (65305, None, None),
        "mode5_timer1_start": (40971, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode5_timer1_duration": (40972, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode5_timer2_start": (40973, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode5_timer2_duration": (40974, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode5_timer2_on_temp": (40975, lambda x: x / 2, lambda x: round(x * 2)),
        "mode6_timer1_start": (40976, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode6_timer1_duration": (40977, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode6_timer2_start": (40991, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode6_timer2_duration": (40992, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode6_timer2_on_temp": (40978, lambda x: x / 2, lambda x: round(x * 2)),
        "mode6_timer2_off_temp": (40979, lambda x: x / 2, lambda x: round(x * 2)),
        "mode7_start": (40980, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode7_duration": (40981, lambda x: int(x / 256), lambda x: int(x) * 256),
        "mode8_day": (
            41000,
            lambda x: option(ReclaimState.days, x - 1),
            lambda x: ReclaimState.days.index(x) + 1,
        ),
        "mode8_start": (41001, lambda x: int(x / 256), lambda x: int(x) * 256),
    }

    def __init__(self, data: dict) -> None:
        """Initialise with modbus data."""
        self.data = data

    @property
    def firmware_version(self) -> str:
        """Firmware version as the app shows it, e.g. 1.04B1."""
        try:
            version, build = self.data[18], self.data[19]
        except KeyError as e:
            raise AttributeError from e
        return f"{version >> 8}.{version & 0xFF:02d}B{build >> 8}"

    @property
    def run_status(self) -> str | None:
        """Why the heat pump is running, or None if the reason is not known."""
        reason = self.run_reasons.get(self.run_reason)
        if reason is None and not self.pump:
            return "Off"
        return reason

    @property
    def error_text(self) -> str:
        """Message for the current error code."""
        code = self.error_code
        if code in NO_ERROR:
            return "No error"
        return ERROR_CODES.get(code, f"Unknown error ({code})")

    @property
    def active_faults(self) -> list[str]:
        """Messages for every fault flag bit that is set."""
        return [
            table.get(bit, f"Unknown fault (register {reg}, bit {bit})")
            for reg, value, table in (
                (48, self.fault_flags_1, FAULT_FLAGS_1),
                (49, self.fault_flags_2, FAULT_FLAGS_2),
            )
            for bit in range(16)
            if value & (1 << bit)
        ]

    @property
    def fault_text(self) -> str:
        """Active faults as one string, within the state length limit."""
        return ", ".join(self.active_faults)[:255] or "None"

    @property
    def problem(self) -> bool:
        """Whether an error code or fault flag is set."""
        return bool(self.active_faults) or self.error_code not in NO_ERROR

    def _window(self, start: int, duration: int) -> str:
        return f"{start:02d}:00 to {(start + duration) % 24:02d}:00"

    @property
    def mode2_window(self) -> str:
        """Off-Peak 1 run window."""
        return self._window(self.mode2_start, self.mode2_duration)

    @property
    def mode3_window(self) -> str:
        """Off-Peak 2 run window."""
        return self._window(self.mode3_start, self.mode3_duration)

    @property
    def mode4_window(self) -> str:
        """PV Connectivity run window."""
        return self._window(self.mode4_start, self.mode4_duration)

    @property
    def controller_clock(self) -> datetime:
        """Controller local time, without a time zone."""
        try:
            return datetime(
                self.clock_year,
                self.clock_month,
                self.clock_day,
                self.clock_hour,
                self.clock_minute,
                self.clock_second,
            )
        except ValueError as e:
            raise AttributeError from e

    def __getattr__(self, name: str):
        """Return a processed attribute."""
        try:
            mb = self.modbus_map[name]
            if mb[1]:
                return mb[1](self.data[mb[0]])

            return self.data[mb[0]]
        except (IndexError, KeyError) as e:
            raise AttributeError from e


class MessageListener:
    """Message Listener."""

    def on_message(self, state: ReclaimState) -> None:
        """Process device state updates."""


class ReclaimV2:
    """ReclaimV2 HPHWS Controller."""

    def __init__(self, unique_id: int, cacert: str, certificate: str, key: str) -> None:
        """Initialize."""
        self.unique_id = unique_id
        self.cacert = cacert
        self.certificate = certificate
        self.key = key

        self._client = None
        self._connected = False
        self._listener_task = None
        self._tls_context = None

        hexid = f"{self.unique_id:#016x}"[2:-2]
        self.subscribe_topic = f"dontek{hexid}/status/psw"
        self.command_topic = f"dontek{hexid}/cmd/psw"

    def connect(self, listener: MessageListener) -> None:
        """Connect to MQTT server and subscribe for updates."""
        self._listener_task = asyncio.create_task(self._listen(listener))

    async def load_certificates(self) -> None:
        """Load the certificate files, raising OSError if they are not usable."""
        loop = asyncio.get_running_loop()
        self._tls_context = await loop.run_in_executor(None, self._create_tls_context)

    def _create_tls_context(self):
        tls_context = ssl.create_default_context(ssl.Purpose.SERVER_AUTH)
        tls_context.load_verify_locations(cafile=self.cacert)
        tls_context.load_cert_chain(certfile=self.certificate, keyfile=self.key)
        tls_context.verify_mode = ssl.CERT_REQUIRED
        tls_context.minimum_version = ssl.TLSVersion.TLSv1_2
        return tls_context

    async def _listen(self, listener: MessageListener):
        self._connected = True
        while self._connected:
            try:
                async with aiomqtt.Client(
                    hostname=AWS_HOSTNAME, port=AWS_PORT, tls_context=self._tls_context
                ) as self._client:
                    _LOGGER.debug("Connected, subscribing to %s", self.subscribe_topic)
                    await self._client.subscribe(self.subscribe_topic)

                    # request initial update
                    await self.request_update()

                    # process messages
                    async for message in self._client.messages:
                        self._process_message(message, listener)

            except aiomqtt.MqttError as mqtt_err:
                _LOGGER.warning("Waiting for retry, error: %s", mqtt_err)
            except Exception as e:  # noqa: BLE001
                _LOGGER.error("Exception in MQTT loop: %s", e)
            finally:
                self._client = None

            # not in the finally block, where it would delay cancellation
            await asyncio.sleep(5)

    async def disconnect(self) -> None:
        """Disconnect from MQTT Server."""
        if self._listener_task is None:
            return
        self._connected = False
        self._listener_task.cancel()
        try:
            await self._listener_task
        except asyncio.CancelledError:
            _LOGGER.debug("listener is cancelled")
        self._listener_task = None
        self._client = None

    def _process_message(self, message, listener: MessageListener):
        try:
            payload = json.loads(message.payload)
            if payload["messageId"] == "read" and payload["modbusReg"] == 1:
                # full modbus packet with all values
                raw = payload["modbusVal"]
                data = {raw[i]: raw[i + 1] for i in range(0, len(raw), 2)}
                _LOGGER.debug("Received modbus data: %s", data)
                state = ReclaimState(data)
                listener.on_message(state)
            elif payload["messageId"] == "write":
                # ack of a command, process so the entities are updated
                values = payload["modbusVal"]
                if len(values) == 1:
                    state = ReclaimState({payload["modbusReg"]: values[0]})
                    _LOGGER.debug("Received modbus data: %s", payload)
                    listener.on_message(state)
            else:
                _LOGGER.warning("Unknown payload: %s", payload)
        except (ValueError, LookupError, TypeError, AttributeError) as e:
            _LOGGER.error("Error processing payload(%s): %r", message.payload, e)

    async def request_update(self) -> None:
        """Send MQTT update request to controller."""
        if not self._connected:
            _LOGGER.warning("Not connected")
            return

        if self._client:
            try:
                await self._client.publish(
                    self.command_topic,
                    json.dumps({"messageId": "read", "modbusReg": 1, "modbusVal": [1]}),
                    qos=1,
                )
            except aiomqtt.exceptions.MqttError as e:
                _LOGGER.error("Error publishing update request: %s", e)

    async def set_value(self, name: str, value: Any) -> None:
        """Send a new value, raising ReclaimError if it could not be sent."""
        register, _, encode = ReclaimState.modbus_map[name]
        if not encode:
            raise ReclaimError(f"{name} is read only")
        if not self._client:
            raise ReclaimError("not connected to the Reclaim cloud")

        try:
            await self._client.publish(
                self.command_topic,
                json.dumps(
                    {
                        "messageId": "write",
                        "modbusReg": register,
                        "modbusVal": [encode(value)],
                    }
                ),
                qos=1,
            )
        except aiomqtt.exceptions.MqttError as e:
            raise ReclaimError(str(e)) from e


async def main():
    """Test harness."""

    class LogMessageListener(MessageListener):
        def on_message(self, state: ReclaimState) -> None:
            _LOGGER.info(state)

    reclaimv2 = ReclaimV2(
        12345, "AmazonRootCA1.pem", "reclaim_cert.pem", "reclaim_key.pem"
    )
    await reclaimv2.connect(LogMessageListener())

    while True:
        _LOGGER.debug("Requesting update")
        await reclaimv2.request_update()
        await asyncio.sleep(10)


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)
    asyncio.run(main())
