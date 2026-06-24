"""Config and options flows for APsystems ECU SunSpec."""

from __future__ import annotations

from typing import Any

import voluptuous as vol

from homeassistant.config_entries import ConfigEntry, ConfigFlow, OptionsFlow
from homeassistant.const import CONF_HOST, CONF_PORT
from homeassistant.core import callback
from homeassistant.data_entry_flow import FlowResult
from homeassistant.helpers import selector

from .const import (
    CONF_INVERTERS,
    CONF_SCAN_INTERVAL,
    CONF_SETUP_MODE,
    CONF_TIMEOUT,
    DEFAULT_PORT,
    DEFAULT_SCAN_INTERVAL,
    DEFAULT_TIMEOUT,
    DOMAIN,
    MAX_DISCOVERY_UNITS,
    SETUP_MANUAL,
    SETUP_SCAN,
)
from .modbus_client import scan_inverters, test_port

STEP_USER_DATA_SCHEMA = vol.Schema(
    {
        vol.Required(CONF_HOST): str,
        vol.Required(CONF_PORT, default=DEFAULT_PORT): int,
        vol.Required(CONF_TIMEOUT, default=DEFAULT_TIMEOUT): int,
        vol.Required(CONF_SCAN_INTERVAL, default=DEFAULT_SCAN_INTERVAL): int,
        vol.Required(CONF_SETUP_MODE, default=SETUP_MANUAL): vol.In(
            {
                SETUP_MANUAL: "Enter unit IDs manually (recommended)",
                SETUP_SCAN: "Scan for inverters (slow)",
            }
        ),
    }
)

MANUAL_INVERTER_SCHEMA = vol.Schema(
    {
        vol.Required("unit_ids"): str,
    }
)

OPTIONS_MANUAL_SCHEMA = vol.Schema(
    {
        vol.Required("unit_id"): vol.All(vol.Coerce(int), vol.Range(min=1, max=247)),
        vol.Optional("serial"): str,
    }
)


def _parse_unit_ids(raw: str) -> list[int]:
    """Parse comma-separated Modbus unit IDs."""
    unit_ids: list[int] = []
    for part in raw.replace(";", ",").split(","):
        part = part.strip()
        if not part:
            continue
        unit_id = int(part)
        if not 1 <= unit_id <= 247:
            raise ValueError(f"invalid unit id {unit_id}")
        if unit_id not in unit_ids:
            unit_ids.append(unit_id)
    return unit_ids


def _inverters_from_unit_ids(unit_ids: list[int]) -> list[dict[str, Any]]:
    return [
        {"unit_id": unit_id, "serial": None, "label": f"Unit {unit_id}"}
        for unit_id in unit_ids
    ]


class ApsystemsConfigFlow(ConfigFlow, domain=DOMAIN):
    """Handle config flow for APsystems ECU SunSpec."""

    VERSION = 1

    @staticmethod
    @callback
    def async_get_options_flow(config_entry: ConfigEntry) -> ApsystemsOptionsFlow:
        return ApsystemsOptionsFlow(config_entry)

    def __init__(self) -> None:
        self._host: str | None = None
        self._port: int = DEFAULT_PORT
        self._timeout: int = DEFAULT_TIMEOUT
        self._scan_interval: int = DEFAULT_SCAN_INTERVAL
        self._setup_mode: str = SETUP_MANUAL
        self._discovered: list[dict[str, Any]] = []

    async def async_step_user(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            self._host = user_input[CONF_HOST]
            self._port = user_input[CONF_PORT]
            self._timeout = user_input[CONF_TIMEOUT]
            self._scan_interval = user_input[CONF_SCAN_INTERVAL]
            self._setup_mode = user_input[CONF_SETUP_MODE]

            try:
                ok = await self.hass.async_add_executor_job(
                    test_port, self._host, self._port, self._timeout
                )
            except Exception:
                ok = False

            if not ok:
                errors["base"] = "cannot_connect"
            elif self._setup_mode == SETUP_MANUAL:
                return await self.async_step_manual()
            return await self.async_step_discover()

        return self.async_show_form(
            step_id="user",
            data_schema=STEP_USER_DATA_SCHEMA,
            errors=errors,
        )

    async def async_step_discover(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is None:
            self._discovered = await self.hass.async_add_executor_job(
                scan_inverters,
                self._host,
                self._port,
                self._timeout,
                MAX_DISCOVERY_UNITS,
            )
            if not self._discovered:
                return await self.async_step_manual()

            options = {
                str(item["unit_id"]): f"{item['label']} (unit {item['unit_id']})"
                for item in self._discovered
            }
            default = list(options.keys())
            schema = vol.Schema(
                {
                    vol.Required("selected", default=default): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options,
                            multiple=True,
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    )
                }
            )
            return self.async_show_form(
                step_id="discover",
                data_schema=schema,
                description_placeholders={"count": str(len(self._discovered))},
                errors={},
            )

        selected = {int(x) for x in user_input["selected"]}
        inverters = [item for item in self._discovered if item["unit_id"] in selected]
        if not inverters:
            return await self.async_step_manual()

        return await self._create_entry(inverters)

    async def async_step_manual(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        errors: dict[str, str] = {}
        if user_input is not None:
            try:
                unit_ids = _parse_unit_ids(user_input["unit_ids"])
            except ValueError:
                errors["base"] = "invalid_unit_ids"
            else:
                if not unit_ids:
                    errors["base"] = "invalid_unit_ids"
                else:
                    return await self._create_entry(_inverters_from_unit_ids(unit_ids))

        return self.async_show_form(
            step_id="manual",
            data_schema=MANUAL_INVERTER_SCHEMA,
            errors=errors,
        )

    async def _create_entry(self, inverters: list[dict[str, Any]]) -> FlowResult:
        assert self._host is not None
        await self.async_set_unique_id(self._host)
        self._abort_if_unique_id_configured()

        return self.async_create_entry(
            title=f"APsystems ECU SunSpec ({self._host})",
            data={
                CONF_HOST: self._host,
                CONF_PORT: self._port,
                CONF_TIMEOUT: self._timeout,
                CONF_SCAN_INTERVAL: self._scan_interval,
                CONF_INVERTERS: inverters,
            },
        )


class ApsystemsOptionsFlow(OptionsFlow):
    """Handle options flow."""

    def __init__(self, config_entry: ConfigEntry) -> None:
        self.config_entry = config_entry

    async def async_step_init(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is not None:
            if user_input.get("action") == "rescan":
                return await self.async_step_rescan()
            if user_input.get("action") == "manual":
                return await self.async_step_add_manual()
            return self.async_create_entry(title="", data=self.config_entry.options)

        return self.async_show_form(
            step_id="init",
            data_schema=vol.Schema(
                {
                    vol.Required("action"): vol.In(
                        {
                            "rescan": "Rescan inverters",
                            "manual": "Add inverter manually",
                            "done": "Done",
                        }
                    )
                }
            ),
        )

    async def async_step_rescan(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        host = self.config_entry.data[CONF_HOST]
        port = self.config_entry.data[CONF_PORT]
        timeout = self.config_entry.data[CONF_TIMEOUT]

        discovered = await self.hass.async_add_executor_job(
            scan_inverters, host, port, timeout, MAX_DISCOVERY_UNITS
        )
        if not discovered:
            return self.async_abort(reason="no_inverters_found")

        if user_input is None:
            options = {
                str(item["unit_id"]): f"{item['label']} (unit {item['unit_id']})"
                for item in discovered
            }
            schema = vol.Schema(
                {
                    vol.Required("selected"): selector.SelectSelector(
                        selector.SelectSelectorConfig(
                            options=options,
                            multiple=True,
                            mode=selector.SelectSelectorMode.LIST,
                        )
                    )
                }
            )
            return self.async_show_form(step_id="rescan", data_schema=schema)

        selected = {int(x) for x in user_input["selected"]}
        inverters = [item for item in discovered if item["unit_id"] in selected]

        new_data = {**self.config_entry.data, CONF_INVERTERS: inverters}
        self.hass.config_entries.async_update_entry(self.config_entry, data=new_data)
        await self.hass.config_entries.async_reload(self.config_entry.entry_id)
        return self.async_create_entry(title="", data={})

    async def async_step_add_manual(self, user_input: dict[str, Any] | None = None) -> FlowResult:
        if user_input is None:
            return self.async_show_form(step_id="add_manual", data_schema=OPTIONS_MANUAL_SCHEMA)

        inverters = list(self.config_entry.data.get(CONF_INVERTERS, []))
        unit_id = user_input["unit_id"]
        if any(int(i["unit_id"]) == unit_id for i in inverters):
            return self.async_abort(reason="already_configured")

        serial = user_input.get("serial")
        inverters.append(
            {"unit_id": unit_id, "serial": serial, "label": serial or f"Unit {unit_id}"}
        )
        new_data = {**self.config_entry.data, CONF_INVERTERS: inverters}
        self.hass.config_entries.async_update_entry(self.config_entry, data=new_data)
        await self.hass.config_entries.async_reload(self.config_entry.entry_id)
        return self.async_create_entry(title="", data={})
