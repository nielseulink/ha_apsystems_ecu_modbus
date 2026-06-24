"""Sensor platform for APsystems ECU-R."""

from __future__ import annotations

from datetime import date
from typing import Any

from homeassistant.components.sensor import (
    SensorDeviceClass,
    SensorEntity,
    SensorStateClass,
)
from homeassistant.config_entries import ConfigEntry
from homeassistant.const import (
    UnitOfElectricCurrent,
    UnitOfElectricPotential,
    UnitOfEnergy,
    UnitOfFrequency,
    UnitOfPower,
    UnitOfTemperature,
)
from homeassistant.core import HomeAssistant
from homeassistant.helpers.device_registry import DeviceInfo
from homeassistant.helpers.restore_state import RestoreEntity
from homeassistant.helpers.update_coordinator import CoordinatorEntity

from .const import DOMAIN
from .coordinator import ApsystemsCoordinator, CoordinatorData
from .modbus_client import InverterReading


async def async_setup_entry(
    hass: HomeAssistant, entry: ConfigEntry, async_add_entities
) -> None:
    coordinator: ApsystemsCoordinator = hass.data[DOMAIN][entry.entry_id]["coordinator"]
    inverters = entry.data.get("inverters", [])

    entities: list[SensorEntity] = [
        ApsystemsTotalInvertersSensor(coordinator, entry),
        ApsystemsOnlineInvertersSensor(coordinator, entry),
        ApsystemsTotalPowerSensor(coordinator, entry),
        ApsystemsTotalEnergySensor(coordinator, entry),
        ApsystemsTodayEnergySensor(coordinator, entry),
    ]

    for inv in inverters:
        unit_id = int(inv["unit_id"])
        serial = inv.get("serial")
        label = inv.get("label") or serial or f"Unit {unit_id}"
        entities.extend(
            [
                ApsystemsInverterSensor(coordinator, entry, unit_id, label, serial, "power", SensorDeviceClass.POWER, UnitOfPower.WATT, SensorStateClass.MEASUREMENT),
                ApsystemsInverterSensor(coordinator, entry, unit_id, label, serial, "energy", SensorDeviceClass.ENERGY, UnitOfEnergy.KILO_WATT_HOUR, SensorStateClass.TOTAL_INCREASING, scale=1.0),
                ApsystemsInverterSensor(coordinator, entry, unit_id, label, serial, "frequency", SensorDeviceClass.FREQUENCY, UnitOfFrequency.HERTZ, SensorStateClass.MEASUREMENT),
                ApsystemsInverterSensor(coordinator, entry, unit_id, label, serial, "voltage", SensorDeviceClass.VOLTAGE, UnitOfElectricPotential.VOLT, SensorStateClass.MEASUREMENT),
                ApsystemsInverterSensor(coordinator, entry, unit_id, label, serial, "current", SensorDeviceClass.CURRENT, UnitOfElectricCurrent.AMPERE, SensorStateClass.MEASUREMENT),
                ApsystemsInverterSensor(coordinator, entry, unit_id, label, serial, "temperature", SensorDeviceClass.TEMPERATURE, UnitOfTemperature.CELSIUS, SensorStateClass.MEASUREMENT),
                ApsystemsInputSensor(coordinator, entry, unit_id, label, serial, 1, "power", SensorDeviceClass.POWER, UnitOfPower.WATT),
                ApsystemsInputSensor(coordinator, entry, unit_id, label, serial, 1, "voltage", SensorDeviceClass.VOLTAGE, UnitOfElectricPotential.VOLT),
                ApsystemsInputSensor(coordinator, entry, unit_id, label, serial, 1, "current", SensorDeviceClass.CURRENT, UnitOfElectricCurrent.AMPERE),
                ApsystemsInputSensor(coordinator, entry, unit_id, label, serial, 2, "power", SensorDeviceClass.POWER, UnitOfPower.WATT),
                ApsystemsInputSensor(coordinator, entry, unit_id, label, serial, 2, "voltage", SensorDeviceClass.VOLTAGE, UnitOfElectricPotential.VOLT),
                ApsystemsInputSensor(coordinator, entry, unit_id, label, serial, 2, "current", SensorDeviceClass.CURRENT, UnitOfElectricCurrent.AMPERE),
            ]
        )

    async_add_entities(entities)


def _ecu_device_info(entry: ConfigEntry) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id)},
        name="APsystems ECU-R",
        manufacturer="APsystems",
        model="ECU-R",
        configuration_url=f"http://{entry.data['host']}",
    )


def _inverter_device_info(entry: ConfigEntry, unit_id: int, label: str, serial: str | None) -> DeviceInfo:
    return DeviceInfo(
        identifiers={(DOMAIN, entry.entry_id, str(unit_id))},
        name=f"APsystems {label}",
        manufacturer="APsystems",
        model="Micro Inverter",
        serial_number=serial,
        via_device=(DOMAIN, entry.entry_id),
    )


class ApsystemsCoordinatorSensor(CoordinatorEntity[ApsystemsCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(self, coordinator: ApsystemsCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator)
        self._entry = entry
        self._attr_device_info = _ecu_device_info(entry)

    @property
    def available(self) -> bool:
        return self.coordinator.last_update_success


class ApsystemsTotalInvertersSensor(ApsystemsCoordinatorSensor):
    _attr_name = "Total inverters"
    _attr_icon = "mdi:solar-power"
    _attr_native_unit_of_measurement = "inverters"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: ApsystemsCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_total_inverters"

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data
        return data.total_inverters if data else None


class ApsystemsOnlineInvertersSensor(ApsystemsCoordinatorSensor):
    _attr_name = "Online inverters"
    _attr_icon = "mdi:solar-power-variant"
    _attr_native_unit_of_measurement = "inverters"
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: ApsystemsCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_online_inverters"

    @property
    def native_value(self) -> int | None:
        data = self.coordinator.data
        return data.online_inverters if data else None


class ApsystemsTotalPowerSensor(ApsystemsCoordinatorSensor):
    _attr_name = "Total power"
    _attr_device_class = SensorDeviceClass.POWER
    _attr_native_unit_of_measurement = UnitOfPower.WATT
    _attr_state_class = SensorStateClass.MEASUREMENT

    def __init__(self, coordinator: ApsystemsCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_total_power"

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        return round(data.total_power_w, 1) if data and data.total_power_w is not None else None


class ApsystemsTotalEnergySensor(ApsystemsCoordinatorSensor):
    _attr_name = "Total energy"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, coordinator: ApsystemsCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_total_energy"

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        return round(data.total_energy_kwh, 3) if data and data.total_energy_kwh is not None else None


class ApsystemsTodayEnergySensor(ApsystemsCoordinatorSensor, RestoreEntity):
    _attr_name = "Today energy"
    _attr_device_class = SensorDeviceClass.ENERGY
    _attr_native_unit_of_measurement = UnitOfEnergy.KILO_WATT_HOUR
    _attr_state_class = SensorStateClass.TOTAL_INCREASING

    def __init__(self, coordinator: ApsystemsCoordinator, entry: ConfigEntry) -> None:
        super().__init__(coordinator, entry)
        self._attr_unique_id = f"{entry.entry_id}_today_energy"

    async def async_added_to_hass(self) -> None:
        await super().async_added_to_hass()
        if (last := await self.async_get_last_state()) and last.attributes:
            baseline_date = last.attributes.get("baseline_date")
            baseline_kwh = last.attributes.get("baseline_kwh")
            if baseline_date is not None and baseline_kwh is not None:
                self.coordinator.set_energy_baseline(date.fromisoformat(baseline_date), float(baseline_kwh))

    @property
    def extra_state_attributes(self) -> dict[str, Any]:
        tracker = self.coordinator._daily_energy
        return {
            "baseline_date": tracker.baseline_date.isoformat() if tracker.baseline_date else None,
            "baseline_kwh": tracker.baseline_kwh,
        }

    @property
    def native_value(self) -> float | None:
        data = self.coordinator.data
        return round(data.today_energy_kwh, 3) if data and data.today_energy_kwh is not None else None


class ApsystemsInverterSensor(CoordinatorEntity[ApsystemsCoordinator], SensorEntity):
    _attr_has_entity_name = True

    FIELD_MAP = {
        "power": ("power_w", None),
        "energy": ("energy_kwh", None),
        "frequency": ("frequency_hz", None),
        "voltage": ("voltage_v", None),
        "current": ("current_a", None),
        "temperature": ("temperature_c", None),
    }

    NAME_MAP = {
        "power": "Power",
        "energy": "Energy",
        "frequency": "Frequency",
        "voltage": "Voltage",
        "current": "Current",
        "temperature": "Temperature",
    }

    def __init__(
        self,
        coordinator: ApsystemsCoordinator,
        entry: ConfigEntry,
        unit_id: int,
        label: str,
        serial: str | None,
        field: str,
        device_class: SensorDeviceClass,
        unit: str,
        state_class: SensorStateClass,
        scale: float = 1.0,
    ) -> None:
        super().__init__(coordinator)
        self._unit_id = unit_id
        self._field = field
        self._scale = scale
        self._attr_name = self.NAME_MAP[field]
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = state_class
        self._attr_unique_id = f"{entry.entry_id}_{unit_id}_{field}"
        self._attr_device_info = _inverter_device_info(entry, unit_id, label, serial)

    @property
    def available(self) -> bool:
        reading = self._reading
        return self.coordinator.last_update_success and reading is not None and reading.online

    @property
    def _reading(self) -> InverterReading | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.inverters.get(self._unit_id)

    @property
    def native_value(self) -> float | None:
        reading = self._reading
        if not reading:
            return None
        attr, _ = self.FIELD_MAP[self._field]
        value = getattr(reading, attr)
        if value is None:
            return None
        return round(value * self._scale, 3 if self._field == "energy" else 2)


class ApsystemsInputSensor(CoordinatorEntity[ApsystemsCoordinator], SensorEntity):
    _attr_has_entity_name = True

    def __init__(
        self,
        coordinator: ApsystemsCoordinator,
        entry: ConfigEntry,
        unit_id: int,
        label: str,
        serial: str | None,
        input_id: int,
        field: str,
        device_class: SensorDeviceClass,
        unit: str,
    ) -> None:
        super().__init__(coordinator)
        self._unit_id = unit_id
        self._input_id = input_id
        self._field = field
        self._attr_name = f"Input {input_id} {field.capitalize()}"
        self._attr_device_class = device_class
        self._attr_native_unit_of_measurement = unit
        self._attr_state_class = SensorStateClass.MEASUREMENT
        self._attr_unique_id = f"{entry.entry_id}_{unit_id}_input{input_id}_{field}"
        self._attr_device_info = _inverter_device_info(entry, unit_id, label, serial)

    @property
    def available(self) -> bool:
        reading = self._reading
        return self.coordinator.last_update_success and reading is not None and reading.online

    @property
    def _reading(self) -> InverterReading | None:
        if not self.coordinator.data:
            return None
        return self.coordinator.data.inverters.get(self._unit_id)

    @property
    def native_value(self) -> float | None:
        reading = self._reading
        if not reading:
            return None
        inp = next((i for i in reading.inputs if i.input_id == self._input_id), None)
        if not inp:
            return None
        attr = {"power": "power_w", "voltage": "voltage_v", "current": "current_a"}[self._field]
        value = getattr(inp, attr)
        return round(value, 2) if value is not None else None
