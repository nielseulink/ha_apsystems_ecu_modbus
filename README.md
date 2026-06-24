# ☀️ APsystems ECU SunSpec for Home Assistant

[![HACS Custom](https://img.shields.io/badge/HACS-Custom-orange?style=flat-square)](https://github.com/hacs/default)
[![HA](https://img.shields.io/badge/Home%20Assistant-2024.1+-41BDF5?style=flat-square)](https://www.home-assistant.io/)
[![GitHub release](https://img.shields.io/github/v/release/nielseulink/ha_apsystems_ecu?label=release&style=flat-square)](https://github.com/nielseulink/ha_apsystems_ecu/releases)

Connect Home Assistant to **APsystems ECU** micro inverters via **Modbus TCP / SunSpec** (port 502) — the same approach used by EVCC. Poll per-inverter power, energy, and panel data, with system totals and one HA device per micro inverter (unlike native `modbus:` YAML).

---

## Table of contents

- [Features](#-features)
- [Installation](#-installation)
  - [HACS (recommended)](#hacs-recommended)
  - [Manual](#manual)
- [Initial setup](#-initial-setup)
- [Entities overview](#-entities-overview)
- [Modbus notes](#-modbus-notes)
- [Requirements](#-requirements)
- [Links](#-links)

---

## ✨ Features

| Area | What you get |
|------|----------------|
| **ECU hub** | Total/online inverters, total power, total energy, today energy |
| **Per inverter** | Power, energy, frequency, voltage, current, temperature |
| **Per PV input** | Input 1/2 power, voltage, current (SunSpec model 114) |
| **Config flow** | Host, port, timeout, scan interval, automatic inverter discovery |
| **Options flow** | Rescan inverters, add manually by Modbus unit ID |

---

## 📦 Installation

### HACS (recommended)

This integration is **not** in the default HACS store. Add it as a **custom repository**:

1. **HACS** → menu → **Custom repositories**
2. **Repository:** `https://github.com/nielseulink/ha_apsystems_ecu`
3. **Category:** **Integration** → **Add**
4. Open the integration in HACS → **Download**
5. **Restart** Home Assistant

### Manual

1. Copy the folder `custom_components/apsystems_ecu/` into `<config>/custom_components/`
2. Restart Home Assistant

---

## 🔧 Initial setup

1. Ensure the **ECU-R** has a fixed IP on your LAN and Modbus TCP is enabled (port **502**).
2. **Settings** → **Devices & services** → **Add integration** → **APsystems ECU SunSpec**
3. Fill in:
   - **Host** — e.g. `192.168.1.100`
   - **Port** — default `502`
   - **Timeout** & **scan interval** — default 5 s / 60 s
   - **Setup method** — choose **Enter unit IDs manually (recommended)** for instant setup, or **Scan for inverters** if you don't know the unit IDs
4. For manual setup, enter unit IDs from the APsystems app, e.g. `1, 2, 3`.

After setup you should see one **APsystems ECU-R** hub device and one device per configured micro inverter.

---

## 📊 Entities overview

**ECU sensors:** total inverters, online inverters, total power, total energy (lifetime), today energy.

**Per inverter:** power, energy, frequency, voltage, current, temperature.

**Per PV input:** input 1/2 power, voltage, current.

---

## ⚡ Modbus notes

- Per-inverter SunSpec data is on Modbus unit IDs `1`, `2`, `3`, etc.
- No reliable ECU-level aggregate Modbus unit was found; system totals are **computed** from configured inverters.
- **Today energy** uses a restored daily baseline when no ECU daily register is available.
- Stop other Modbus clients (e.g. **EVCC**) if discovery fails with timeouts — the ECU may only accept one Modbus connection at a time.

This integration uses Modbus TCP / SunSpec on port **502**. It does **not** use the proprietary APS protocol on port **8899** (used by [homeassistant-apsystems_ecu_reader](https://github.com/HAEdwin/homeassistant-apsystems_ecu_reader)).

---

## ✅ Requirements

- **Home Assistant** 2024.1+
- **APsystems ECU-R** (or compatible ECU exposing SunSpec on Modbus TCP)
- Network access from Home Assistant to the ECU

---

## 🔗 Links

| Resource | URL |
|----------|-----|
| This repository | [github.com/nielseulink/ha_apsystems_ecu](https://github.com/nielseulink/ha_apsystems_ecu) |
| Releases | [github.com/nielseulink/ha_apsystems_ecu/releases](https://github.com/nielseulink/ha_apsystems_ecu/releases) |
| Issues | [github.com/nielseulink/ha_apsystems_ecu/issues](https://github.com/nielseulink/ha_apsystems_ecu/issues) |
| Alternative integration | [HAEdwin/homeassistant-apsystems_ecu_reader](https://github.com/HAEdwin/homeassistant-apsystems_ecu_reader) (port 8899) |
