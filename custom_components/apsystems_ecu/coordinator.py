"""Data update coordinator for APsystems ECU-R."""

from __future__ import annotations

import logging
from dataclasses import dataclass, field
from datetime import date, timedelta
from typing import Any

from homeassistant.core import HomeAssistant
from homeassistant.helpers.update_coordinator import DataUpdateCoordinator

from .const import DOMAIN
from .daily_energy import DailyEnergyTracker
from .modbus_client import InverterReading, read_inverter

_LOGGER = logging.getLogger(__name__)


@dataclass
class CoordinatorData:
    """Coordinator snapshot."""

    inverters: dict[int, InverterReading] = field(default_factory=dict)
    total_inverters: int = 0
    online_inverters: int = 0
    total_power_w: float | None = None
    total_energy_kwh: float | None = None
    today_energy_kwh: float | None = None


class ApsystemsCoordinator(DataUpdateCoordinator[CoordinatorData]):
    """Poll all configured inverters once per update."""

    def __init__(
        self,
        hass: HomeAssistant,
        host: str,
        port: int,
        timeout: int,
        scan_interval: int,
        inverters: list[dict[str, Any]],
    ) -> None:
        super().__init__(
            hass,
            _LOGGER,
            name=DOMAIN,
            update_interval=timedelta(seconds=scan_interval),
        )
        self.host = host
        self.port = port
        self.timeout = timeout
        self.inverters = inverters
        self._daily_energy = DailyEnergyTracker()

    async def _async_update_data(self) -> CoordinatorData:
        readings: dict[int, InverterReading] = {}
        online = 0
        total_power = 0.0
        total_energy = 0.0
        have_power = False
        have_energy = False

        for inv in self.inverters:
            unit_id = int(inv["unit_id"])
            reading = await self.hass.async_add_executor_job(
                read_inverter, self.host, self.port, unit_id, self.timeout
            )
            readings[unit_id] = reading
            if reading.online:
                online += 1
                if reading.power_w is not None:
                    total_power += reading.power_w
                    have_power = True
                if reading.energy_kwh is not None:
                    total_energy += reading.energy_kwh
                    have_energy = True

        if online == 0:
            _LOGGER.warning("No inverters responded on this poll")

        data = CoordinatorData(
            inverters=readings,
            total_inverters=len(self.inverters),
            online_inverters=online,
            total_power_w=total_power if have_power else None,
            total_energy_kwh=total_energy if have_energy else None,
        )
        data.today_energy_kwh = self._daily_energy.compute(data.total_energy_kwh)
        return data

    def set_energy_baseline(self, baseline_date: date, baseline_kwh: float) -> None:
        """Restore persisted daily baseline."""
        self._daily_energy.restore(baseline_date, baseline_kwh)
