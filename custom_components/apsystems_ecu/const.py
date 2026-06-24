"""Constants for APsystems ECU-R integration."""

DOMAIN = "apsystems_ecu"

CONF_HOST = "host"
CONF_PORT = "port"
CONF_TIMEOUT = "timeout"
CONF_SCAN_INTERVAL = "scan_interval"
CONF_INVERTERS = "inverters"

DEFAULT_PORT = 502
DEFAULT_TIMEOUT = 5
DEFAULT_SCAN_INTERVAL = 60

CONF_SETUP_MODE = "setup_mode"
SETUP_MANUAL = "manual"
SETUP_SCAN = "scan"

# SunSpec base address (raw holding register).
SUNSPEC_BASE = 40000
SUNS_SIGNATURE = (0x5375, 0x6E53)

# Model 111 float offsets from model anchor.
REG_POWER = 20
REG_FREQUENCY = 22
REG_VOLTAGE = 14
REG_CURRENT = 0
REG_ENERGY_WH = 30
REG_TEMPERATURE = 38

# APsystems model 114 / DC input offsets from model 114 anchor.
REG_INPUT1_VOLTAGE = 28
REG_INPUT2_VOLTAGE = 30
REG_INPUT1_CURRENT = 44
REG_INPUT2_CURRENT = 46
REG_INPUT1_POWER = 40246  # absolute address
REG_INPUT2_POWER = 40248

# Model 1 common block serial offset from model 1 anchor.
REG_SERIAL_OFFSET = 52
REG_SERIAL_LENGTH = 16

MAX_DISCOVERY_UNITS = 32

PLATFORMS = ["sensor"]
