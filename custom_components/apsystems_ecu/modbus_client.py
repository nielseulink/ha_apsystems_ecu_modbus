"""Raw Modbus/TCP client for APsystems ECU-R SunSpec registers."""

from __future__ import annotations

import logging
import socket
import struct
from dataclasses import dataclass, field
from types import TracebackType

from .const import (
    REG_CURRENT,
    REG_ENERGY_WH,
    REG_FREQUENCY,
    REG_INPUT1_CURRENT,
    REG_INPUT1_POWER,
    REG_INPUT1_VOLTAGE,
    REG_INPUT2_CURRENT,
    REG_INPUT2_POWER,
    REG_INPUT2_VOLTAGE,
    REG_POWER,
    REG_SERIAL_LENGTH,
    REG_SERIAL_OFFSET,
    REG_TEMPERATURE,
    REG_VOLTAGE,
    SUNS_SIGNATURE,
    SUNSPEC_BASE,
)
from .register_decode import float32, sanitize

_LOGGER = logging.getLogger(__name__)


@dataclass
class SunSpecModel:
    """Discovered SunSpec model header."""

    model_id: int
    length: int
    anchor: int


@dataclass
class InputReading:
    """Per PV input reading."""

    input_id: int
    power_w: float | None = None
    voltage_v: float | None = None
    current_a: float | None = None


@dataclass
class InverterReading:
    """All readings for one micro inverter unit."""

    unit_id: int
    online: bool = False
    serial: str | None = None
    power_w: float | None = None
    energy_kwh: float | None = None
    frequency_hz: float | None = None
    voltage_v: float | None = None
    current_a: float | None = None
    temperature_c: float | None = None
    inputs: list[InputReading] = field(default_factory=list)
    error: str | None = None


class ModbusTcpClient:
    """Minimal Modbus/TCP holding register client."""

    def __init__(self, host: str, port: int, unit_id: int, timeout: float) -> None:
        self.host = host
        self.port = port
        self.unit_id = unit_id
        self.timeout = timeout
        self._transaction_id = 1
        self._sock: socket.socket | None = None

    def __enter__(self) -> ModbusTcpClient:
        self.connect()
        return self

    def __exit__(
        self,
        exc_type: type[BaseException] | None,
        exc: BaseException | None,
        tb: TracebackType | None,
    ) -> None:
        self.close()

    def connect(self) -> None:
        if self._sock is None:
            self._sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
            self._sock.settimeout(self.timeout)

    def close(self) -> None:
        if self._sock is not None:
            self._sock.close()
            self._sock = None

    def read_holding_registers(self, address: int, count: int) -> list[int]:
        """Read holding registers and return list of uint16 values."""
        self.connect()
        assert self._sock is not None

        transaction_id = self._transaction_id
        self._transaction_id += 1

        pdu = struct.pack(">BHH", 3, address, count)
        request = struct.pack(">HHHB", transaction_id, 0, len(pdu) + 1, self.unit_id)
        request += pdu

        self._sock.sendall(request)
        header = _recv_exact(self._sock, 7)
        _tid, protocol_id, length, response_unit = struct.unpack(">HHHB", header)
        body = _recv_exact(self._sock, length - 1)

        if _tid != transaction_id:
            raise OSError(f"unexpected transaction id {_tid}")
        if protocol_id != 0:
            raise OSError(f"unexpected protocol id {protocol_id}")
        if response_unit != self.unit_id:
            raise OSError(f"unexpected unit id {response_unit}")

        function_code = body[0]
        if function_code & 0x80:
            code = body[1] if len(body) > 1 else None
            raise OSError(f"modbus exception code {code}")
        if function_code != 3:
            raise OSError(f"unexpected function code {function_code}")

        byte_count = body[1]
        payload = body[2 : 2 + byte_count]
        if len(payload) != count * 2:
            raise OSError("unexpected payload length")

        return list(struct.unpack(f">{count}H", payload))


def _recv_exact(sock: socket.socket, size: int) -> bytes:
    data = b""
    while len(data) < size:
        chunk = sock.recv(size - len(data))
        if not chunk:
            raise ConnectionError("connection closed")
        data += chunk
    return data


def discover_models(client: ModbusTcpClient) -> list[SunSpecModel]:
    """Discover SunSpec model chain starting at base 40000."""
    if client.read_holding_registers(SUNSPEC_BASE, 2) != list(SUNS_SIGNATURE):
        return []

    models: list[SunSpecModel] = []
    offset = 2
    for _ in range(50):
        model_id, length = client.read_holding_registers(SUNSPEC_BASE + offset, 2)
        anchor = SUNSPEC_BASE + offset + 2
        models.append(SunSpecModel(model_id, length, anchor))

        if model_id == 0xFFFF:
            break
        if model_id == 0 and length == 0:
            break
        offset += 2 + length
    return models


def read_serial(client: ModbusTcpClient, models: list[SunSpecModel]) -> str | None:
    """Read serial number from SunSpec common model 1."""
    common = next((m for m in models if m.model_id == 1), None)
    if not common:
        return None
    regs = client.read_holding_registers(common.anchor + REG_SERIAL_OFFSET, REG_SERIAL_LENGTH)
    chars: list[str] = []
    for reg in regs:
        hi = reg >> 8
        lo = reg & 0xFF
        if hi:
            chars.append(chr(hi))
        if lo:
            chars.append(chr(lo))
    serial = "".join(c for c in chars if c.isprintable()).strip()
    return serial or None


def read_inverter(
    host: str,
    port: int,
    unit_id: int,
    timeout: float,
) -> InverterReading:
    """Read all known inverter registers for one unit."""
    result = InverterReading(unit_id=unit_id)
    client = ModbusTcpClient(host, port, unit_id, timeout)

    try:
        with client:
            models = discover_models(client)
            if not models:
                result.error = "no SunSpec signature"
                return result

            result.serial = read_serial(client, models)
            inv111 = next((m for m in models if m.model_id == 111), None)
            if inv111:
                anchor = inv111.anchor
                result.power_w = sanitize(float32(client.read_holding_registers(anchor + REG_POWER, 2)))
                result.energy_kwh = sanitize(
                    float32(client.read_holding_registers(anchor + REG_ENERGY_WH, 2)) / 1000
                )
                result.frequency_hz = sanitize(
                    float32(client.read_holding_registers(anchor + REG_FREQUENCY, 2))
                )
                result.voltage_v = sanitize(
                    float32(client.read_holding_registers(anchor + REG_VOLTAGE, 2))
                )
                result.current_a = sanitize(
                    float32(client.read_holding_registers(anchor + REG_CURRENT, 2))
                )
                result.temperature_c = sanitize(
                    float32(client.read_holding_registers(anchor + REG_TEMPERATURE, 2))
                )

            model114 = next((m for m in models if m.model_id == 114), None)
            if model114:
                anchor = model114.anchor
                inputs = [
                    InputReading(
                        input_id=1,
                        voltage_v=sanitize(
                            float32(client.read_holding_registers(anchor + REG_INPUT1_VOLTAGE, 2))
                        ),
                        current_a=sanitize(
                            float32(client.read_holding_registers(anchor + REG_INPUT1_CURRENT, 2))
                        ),
                        power_w=sanitize(float32(client.read_holding_registers(REG_INPUT1_POWER, 2))),
                    ),
                    InputReading(
                        input_id=2,
                        voltage_v=sanitize(
                            float32(client.read_holding_registers(anchor + REG_INPUT2_VOLTAGE, 2))
                        ),
                        current_a=sanitize(
                            float32(client.read_holding_registers(anchor + REG_INPUT2_CURRENT, 2))
                        ),
                        power_w=sanitize(float32(client.read_holding_registers(REG_INPUT2_POWER, 2))),
                    ),
                ]
                result.inputs = inputs

            result.online = result.power_w is not None
    except Exception as err:
        _LOGGER.debug("Failed reading unit %s: %s", unit_id, err)
        result.error = str(err)

    return result


def scan_inverters(
    host: str,
    port: int,
    timeout: float,
    max_units: int = 32,
) -> list[dict]:
    """Scan unit IDs 1..max_units for SunSpec inverters."""
    found: list[dict] = []
    for unit_id in range(1, max_units + 1):
        reading = read_inverter(host, port, unit_id, timeout)
        if reading.online or reading.serial:
            label = reading.serial or f"Unit {unit_id}"
            found.append({"unit_id": unit_id, "serial": reading.serial, "label": label})
    return found


def test_port(host: str, port: int, timeout: float) -> bool:
    """Return True if the Modbus TCP port accepts a connection."""
    try:
        with socket.create_connection((host, port), timeout=timeout):
            return True
    except OSError:
        return False


def test_connection(host: str, port: int, timeout: float) -> bool:
    """Return True if at least one inverter responds on the ECU."""
    return len(scan_inverters(host, port, timeout, max_units=8)) > 0
