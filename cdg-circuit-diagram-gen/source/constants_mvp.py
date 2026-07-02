"""CDG constants — board catalogue, component metadata, and layout parameters.

MVP scope: all values here are specific to the Anveil MVP
(XIAO nRF52840 + ~12 components). When adding a second board or expanding the
component library, add parallel constant blocks rather than patching these.
"""

import uuid

# ---------------------------------------------------------------------------
# Canvas / placement  [MVP layout]
# ---------------------------------------------------------------------------
CANVAS_W, CANVAS_H = 3000, 2500
BOARD_X,  BOARD_Y  = 1800, 1250
CELL_W,   CELL_H   =   80,  60
GROUP_GAP = 30

# X start for components — left side placed close to MCU (eliminates dead zone).
# Left side: top component is at COMP_START_X (close to MCU), x decreases to
# COMP_START_X + GRAD_RANGE_LEFT for the bottom component.
COMP_START_X = 1550

# ---------------------------------------------------------------------------
# GUID helpers — deterministic, stable across runs
# ---------------------------------------------------------------------------
_ANVEIL_NS = uuid.UUID("f4e6a100-cd90-0000-0000-416e76656c61")


def _type_guid(type_name: str) -> str:
    return str(uuid.uuid5(_ANVEIL_NS, type_name))


# ---------------------------------------------------------------------------
# Board  [MVP: XIAO nRF52840 Sense+]
# ---------------------------------------------------------------------------
BOARD_TYPE = "xiao-nrf52840-sense-plus"
BOARD_GUID = _type_guid(BOARD_TYPE)
BOARD_SZ   = 240

# All physical pads on the MVP board. resolve_nets validates against this set.
BOARD_PADS = {
    "D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9",
    "D10", "D11", "D12",
    "LED_RED", "LED_GREEN", "LED_BLUE",
    "BATTERY",
    "RESET", "P0.13", "P0.14", "P0.17",
    "USB_D+", "USB_D-", "VBUS",
    "P0.20", "P0.21", "P0.22", "P0.23", "P0.24", "P0.25",
    "INTERNAL_I2C_SDA", "INTERNAL_I2C_SCL",
    "6D_INT1", "P1.00", "P0.16",
    "ANT", "PCB_ANT",
}

# ---------------------------------------------------------------------------
# Component types  [MVP components + synthetic rail/passive types]
# ---------------------------------------------------------------------------

# Stable GUIDs — one per component type.
TYPE_GUID = {t: _type_guid(t) for t in [
    "button", "simple_led", "passive_piezo", "gp_output", "gp_input",
    "adc_in", "reset_button", "lipo_charger", "usb_cdc", "qspi_flash",
    "imu_6axis", "pdm_microphone", "rf_switch", "pcb_antenna",
    # synthetic types injected by rails.py
    "resistor", "power_vcc", "power_gnd",
]}
# Override with stable hard-coded GUIDs from the XML files for new types.
# us_resistor (zigzag) from git-submodule/circuit-diagram-components/common/us_resistor
TYPE_GUID["resistor"]  = "7d06ac97-1dd4-43a3-b412-7dbc72b3c4e1"
TYPE_GUID["power_vcc"] = "bb2c3d4e-5f6a-789b-cdef-012345678901"
TYPE_GUID["power_gnd"] = "cc3d4e5f-6a7b-89cd-ef01-234567890123"

# sz = component length along its orientation axis in the circuit document.
TYPE_SZ = {
    "button":          60,
    "simple_led":      60,
    "passive_piezo":   60,
    "gp_output":       50,
    "gp_input":        50,
    "adc_in":          80,
    "reset_button":    60,
    "lipo_charger":    80,
    "usb_cdc":         80,
    "qspi_flash":      90,
    "imu_6axis":       80,
    "pdm_microphone":  80,
    "rf_switch":       60,
    "pcb_antenna":     50,
    # synthetic
    "resistor":        70,
    "power_vcc":       20,
    "power_gnd":       25,
}

# Placement order: components grouped by type in the generated layout.
TYPE_ORDER = [
    "button", "simple_led", "passive_piezo",
    "gp_output", "gp_input", "adc_in",
    "qspi_flash", "usb_cdc", "reset_button",
    "lipo_charger",
]

# Which terminal to use when a component declares a single "pin:" field in YAML.
# NOTE: dig-diy-instructions-gen/source/wiring.py carries a parallel copy —
# keep in sync when adding new component types.
SINGLE_PIN_TERMINAL = {
    "button":        "pin_a",
    "simple_led":    "cathode",
    "passive_piezo": "positive",
    "gp_output":     "pin",
    "gp_input":      "pin",
    "adc_in":        "ain",
    "reset_button":  "pin",
}

# ---------------------------------------------------------------------------
# Wire routing  [MVP: terminal positions and board pad coordinates]
#
# TERMINAL_OFFSETS: (dx, dy) from component placement (cx, cy) to each terminal.
# Derived from each component's <connection> anchor in its symbol XML.
# For vertical ("v") components: (0, sz) is the _End position, (0, 0) is _Start.
# ---------------------------------------------------------------------------
TERMINAL_OFFSETS = {
    "button":         {"pin_a": (60, 0),   "pin_b": (0, 0)},
    "simple_led":     {"anode": (0, 0),    "cathode": (60, 0)},
    "passive_piezo":  {"positive": (0, 0), "negative": (60, 0)},
    "gp_output":      {"pin": (0, 0)},
    "gp_input":       {"pin": (50, 0)},
    "adc_in":         {"ain": (0, 0),  "gnd": (40, 30),  "enable": (40, -30)},
    "reset_button":   {"pin": (0, 0),  "gnd": (60, 0)},
    "lipo_charger":   {"hichg": (0, -10), "chg": (0, 15),  "vbat": (80, -10), "gnd": (80, 15)},
    "usb_cdc":        {"dp": (0, -13),    "dm": (0, 7),    "vbus": (80, -13), "gnd": (80, 7)},
    "imu_6axis":      {"sda": (0, -20),   "scl": (0, 0),   "int1": (0, 20),
                       "vcc": (80, -20),  "gnd": (80, 0)},
    "pdm_microphone": {"clk": (0, -13),   "data": (0, 7),  "vcc": (80, -13),  "gnd": (80, 7)},
    "qspi_flash":     {"cs":   (0, -28),  "sck":  (0, -12), "sio0": (0, 4),   "sio1": (0, 20),
                       "sio2": (90, -28), "sio3": (90, -12), "vcc": (90, 4),   "gnd": (90, 20)},
    "rf_switch":      {"rfc": (0, 0),     "rf1": (60, 0)},
    "pcb_antenna":    {"feed": (0, 0)},
    # synthetic types — orientations specified by _orientation field in component dict
    "resistor":       {"a": (0, 0),      "b": (70, 0)},
    "power_vcc":      {"pwr": (0, 20)},   # at _End for "v" orientation (sz=20)
    "power_gnd":      {"pwr": (0, 0)},    # at _Start for "v" orientation
}

# Absolute (x, y) canvas position of each board pad.
_LEFT_PADS = [
    "D0", "D1", "D2", "D3", "D4", "D5", "D6", "D7", "D8", "D9",
    "D10", "D11", "D12", "LED_RED", "LED_GREEN", "LED_BLUE", "BATTERY",
]
_RIGHT_PADS = [
    "RESET", "P0.13", "P0.14", "P0.17",
    "USB_D+", "USB_D-", "VBUS",
    "P0.20", "P0.21", "P0.22", "P0.23", "P0.24", "P0.25",
    "INTERNAL_I2C_SDA", "INTERNAL_I2C_SCL",
    "6D_INT1", "P1.00", "P0.16", "ANT", "PCB_ANT",
]
BOARD_PAD_XY = {}
for _i, _pad in enumerate(_LEFT_PADS):
    BOARD_PAD_XY[_pad] = (BOARD_X, BOARD_Y - 640 + _i * 80)
for _i, _pad in enumerate(_RIGHT_PADS):
    BOARD_PAD_XY[_pad] = (BOARD_X + BOARD_SZ, BOARD_Y - 760 + _i * 80)

# ---------------------------------------------------------------------------
# Rail injection constants
# ---------------------------------------------------------------------------

RESISTOR_SZ   = TYPE_SZ["resistor"]
VCC_POWER_SZ  = TYPE_SZ["power_vcc"]
GND_POWER_SZ  = TYPE_SZ["power_gnd"]
DEFAULT_PULL_R = 200  # Ohm — default pull-up/pull-down resistor value

# Terminal offsets for vertical ("v") orientation of synthetic components.
TERMINAL_OFFSETS_V = {
    "resistor": {"a": (0, 0), "b": (0, RESISTOR_SZ)},
}

# Which component terminals connect to VCC or GND power rail (secondary pins).
# DNP components are skipped by inject_rails.
RAIL_TERMINALS = {
    "button":        [("pin_b", "gnd")],
    "simple_led":    [],
    "passive_piezo": [("negative", "gnd")],
    "adc_in":        [("gnd", "gnd")],
    "reset_button":  [("gnd", "gnd")],
    "lipo_charger":  [("vbat", "vcc"), ("gnd", "gnd")],
    "usb_cdc":       [("vbus", "vcc_5v"), ("gnd", "gnd")],
    "qspi_flash":    [("vcc", "vcc"),     ("gnd", "gnd")],
    "imu_6axis":     [("vcc", "vcc"),     ("gnd", "gnd")],
    "pdm_microphone":[("vcc", "vcc"),     ("gnd", "gnd")],
}

# Series-R rail terminals: terminal gets VCC (or other rail) via a series resistor stub.
# The resistor is drawn vertically above the terminal (for VCC).
SERIES_R_RAIL_TERMINALS = {
    "simple_led": [("anode", "vcc")],
}

# Which terminal carries the MCU-side signal for pull-up/down injection.
# Only types listed here will receive pull-up/down resistors.
PULL_SIGNAL_TERMINAL = {
    "button":    "pin_a",
    "gp_input":  "pin",
    "gp_output": "pin",
}

# ---------------------------------------------------------------------------
# Power rail layout constants
# ---------------------------------------------------------------------------

VCC_RAIL_Y = 60                          # Y of VCC horizontal bus
GND_RAIL_Y = CANVAS_H - 60              # Y of GND horizontal bus  (= 2440)

# X start for right-side components (connecting to MCU right edge pads).
COMP_RIGHT_X = BOARD_X + BOARD_SZ + 60  # = 2100

# Gradual horizontal alignment: X range spread top-to-bottom on each side.
# Left:  top component at x=1550 (close to MCU), bottom at x=1200 (far).
# Right: top component at x=2100 (close to MCU right edge), bottom at x=2350 (far).
GRAD_RANGE_LEFT  = -350   # left side:  x = 1550 (top) .. 1200 (bottom)
GRAD_RANGE_RIGHT =  250   # right side: x = 2100 (top) .. 2350 (bottom)

# Power trunk lanes — VCC/GND stubs route horizontally to these X positions,
# then vertically to the rail.  Placed outside the component X ranges so stubs
# never cross signal wires.  VCC and GND use SEPARATE columns so their trunks
# never overlap and cannot be mistaken for a short circuit.
VCC_TRUNK_LEFT_X  = 1150   # blue VCC trunk,  left side  (comps: x=1200..1550)
GND_TRUNK_LEFT_X  = 1080   # dark GND trunk,  left side
VCC_TRUNK_RIGHT_X = 2470   # blue VCC trunk,  right side (comps: x=2100..2350)
GND_TRUNK_RIGHT_X = 2410   # dark GND trunk,  right side

# Pad-side lookup sets (derived from the pad lists above).
LEFT_PADS  = set(_LEFT_PADS)
RIGHT_PADS = set(_RIGHT_PADS)

# ---------------------------------------------------------------------------
# Wire color conventions (RGBA 0-255)
# ---------------------------------------------------------------------------
WIRE_COLOR = {
    "gnd":            (32,  32,  32,  255),   # #202020 — GND (near-black)
    "vcc":            (21, 101, 192,  255),   # #1565C0 — main 3.3 V rail (blue)
    "vcc_5v":         (239, 108,   0, 255),   # #EF6C00 — 5 V / VBUS (orange)
    "signal_analog":  (0,   172, 193,  255),   # #00ACC1 — analog signals (cyan, rare)
    "signal_digital": (46,  125,  50,  255),   # #2E7D32 — digital/GPIO signals (green, dominant)
    "control":        (46,  125,  50,  255),   # #2E7D32 — control/dashed nets (green)
    "earth":          (200, 176,   0, 255),   # #C8B000 — earth/PE (yellow)
}
