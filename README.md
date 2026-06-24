# APsystems ECU-R for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange?style=flat-square)](https://github.com/hacs/default)
[![HA](https://img.shields.io/badge/Home%20Assistant-2024.1+-41BDF5?style=flat-square)](https://www.home-assistant.io/)
[![GitHub release](https://img.shields.io/github/v/release/nielseulink/ha_apsystems_ecu?label=release&style=flat-square)](https://github.com/nielseulink/ha_apsystems_ecu/releases)

Connect Home Assistant to **APsystems ECU-R** micro inverters using Modbus TCP and SunSpec holding registers — the same approach used by EVCC.

Unlike the native `modbus:` integration, this custom integration groups sensors under **one device per micro inverter** and supports UI-based setup.

---

## Features

| Area | What you get |
|------|----------------|
| **ECU device** | Total/online inverters, total power, total energy, today energy |
| **Per inverter** | Power, energy, frequency, voltage, current, temperature |
| **Per PV input** | Input 1/2 power, voltage, current (SunSpec model 114) |
| **Config flow** | Host, port, timeout, scan interval, automatic inverter discovery |
| **Options flow** | Rescan inverters, add manually by Modbus unit ID |

---

## Installation

### HACS (recommended)

This integration is **not** in the default HACS store. Add it as a **custom repository**:

1. **HACS** → menu → **Custom repositories**
2. **Repository:** `https://github.com/nielseulink/ha_apsystems_ecu`
3. **Category:** **Integration** → **Add**
4. Open the integration in HACS → **Download**
5. **Restart** Home Assistant

### Manual

1. Copy `custom_components/apsystems_ecu/` into `<config>/custom_components/`
2. Restart Home Assistant

---

## Initial setup

1. Ensure the ECU-R has a **fixed IP** on your LAN and Modbus TCP is enabled (port **502**).
2. **Settings** → **Devices & services** → **Add integration** → **APsystems ECU-R**
3. Enter host, port (default `502`), timeout, and scan interval.
4. Select discovered inverters or add them manually by Modbus unit ID.

After setup you should see:

- 1 **APsystems ECU-R** hub device (system sensors)
- 1 device per configured micro inverter (all inverter sensors grouped underneath)

---

## Notes

- Per-inverter SunSpec data is exposed on Modbus unit IDs `1`, `2`, `3`, etc.
- No reliable ECU-level aggregate Modbus unit was found; system totals are **computed** from configured inverters.
- **Today energy** uses a restored daily baseline when no ECU daily register is available.
- Stop other Modbus clients (e.g. **EVCC**) if discovery fails with timeouts — the ECU may only accept one Modbus connection at a time.
- Default poll interval: **60 seconds**.

This integration uses Modbus TCP / SunSpec on port **502**. It does **not** use the proprietary APS protocol on port **8899** (used by [homeassistant-apsystems_ecu_reader](https://github.com/HAEdwin/homeassistant-apsystems_ecu_reader)).

---

## Requirements

- Home Assistant 2024.1+
- APsystems ECU-R (or compatible ECU exposing SunSpec on Modbus TCP)
- Network access from Home Assistant to the ECU

---

## Links

| Resource | URL |
|----------|-----|
| This repository | [github.com/nielseulink/ha_apsystems_ecu](https://github.com/nielseulink/ha_apsystems_ecu) |
| Releases | [github.com/nielseulink/ha_apsystems_ecu/releases](https://github.com/nielseulink/ha_apsystems_ecu/releases) |
| Issues | [github.com/nielseulink/ha_apsystems_ecu/issues](https://github.com/nielseulink/ha_apsystems_ecu/issues) |
