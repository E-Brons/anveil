"""DIG — Wiring derivation helpers.

Resolves board pad positions, component placements, and electrical nets from a
loaded product.yaml data structure.  The core logic here intentionally mirrors
cdg-circuit-diagram-gen/source/generate.py (resolve_nets / auto_place /
load_board_pads / SINGLE_PIN_TERMINAL).  Both modules read product.yaml
independently — keeping them self-contained — but the mapping tables must be
kept in sync when new component types are added.
"""

import pathlib

import defusedxml.ElementTree as SafeET

# Path to the CDG boards/components library (canonical geometry source).
# DIG reads board pad coords from there rather than duplicating the data file.
_CDG_ROOT = pathlib.Path(__file__).parent.parent.parent / "cdg-circuit-diagram-gen"
_COMP_NS  = "http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/component/xml"

# Placement grid constants — must match CDG so the two views align.
CELL_W, CELL_H = 80, 40
GROUP_GAP       = 20
CANVAS_H        = 1000

# Assembly order for guide steps: most hands-on components first, on-board last.
# NOTE: keep in sync with cdg-circuit-diagram-gen/source/generate.py TYPE_ORDER.
TYPE_ORDER = [
    "button",
    "simple_led",
    "passive_piezo",
    "gp_output",
    "gp_input",
    "adc_in",
    "qspi_flash",
    "usb_cdc",
    "reset_button",
    "lipo_charger",
]

# Maps a component's single "pin:" YAML field to its schematic terminal id.
# NOTE: keep in sync with cdg-circuit-diagram-gen/source/generate.py SINGLE_PIN_TERMINAL.
SINGLE_PIN_TERMINAL = {
    "button":        "pin_a",
    "simple_led":    "anode",
    "passive_piezo": "positive",
    "gp_output":     "pin",
    "gp_input":      "pin",
    "adc_in":        "ain",
    "reset_button":  "pin",
}


def load_board_pads(board_id="xiao-nrf52840-sense-plus"):
    """Return {pad_name: (x, y)} — raw pad coords (no canvas offset applied).

    Coordinates match the board symbol's own coordinate space (0,0 = top-left
    of the board rectangle).  The SVG renderer applies its own viewport offset.
    """
    path = _CDG_ROOT / "boards" / board_id / f"{board_id.split('-')[0]}.cddx"
    # Fallback: try exact board_id as filename stem.
    if not path.exists():
        path = _CDG_ROOT / "boards" / board_id / "xiao.cddx"
    tree = SafeET.parse(str(path))
    root = tree.getroot()
    pads = {}
    for p in root.findall(f"{{{_COMP_NS}}}pads/{{{_COMP_NS}}}pad"):
        name = p.get("name")
        pads[name] = (int(p.get("x", 0)), int(p.get("y", 0)))
    return pads


def auto_place(components):
    """Return {comp_name: (col, row_index)} grid positions for active components.

    Returns integer column/row indices, not pixel coords.  The SVG renderer
    converts these to pixel positions using CELL_W/CELL_H.
    """
    active = [c for c in components if not c.get("dnp")]

    groups = []
    placed = set()
    for tname in TYPE_ORDER:
        grp = [c for c in active if c["type"] == tname and c["name"] not in placed]
        if grp:
            groups.append(grp)
            placed.update(c["name"] for c in grp)
    leftover = [c for c in active if c["name"] not in placed]
    if leftover:
        groups.append(leftover)

    positions = {}
    col, row = 0, 0
    max_rows = (CANVAS_H - 60) // CELL_H
    for grp in groups:
        for comp in grp:
            positions[comp["name"]] = (col, row)
            row += 1
            if row >= max_rows:
                row = 0
                col += 1
        row += 1  # group gap
        if row >= max_rows:
            row = 0
            col += 1
    return positions


def resolve_nets(components, board_pads, comp_by_name):
    """Return list of Net namedtuple-like dicts.

    Each dict has keys:
      net_id  : str
      style   : "solid" | "dashed"
      from_   : ("comp", comp_name, terminal) | ("board", "xiao", pad_name)
      to      : same shape
    """
    nets = []

    for comp in components:
        name  = comp["name"]
        ctype = comp["type"]
        if comp.get("dnp"):
            continue

        # Single-pin components
        if "pin" in comp and ctype in SINGLE_PIN_TERMINAL:
            pad = str(comp["pin"])
            terminal = SINGLE_PIN_TERMINAL[ctype]
            if pad in board_pads:
                nets.append({
                    "net_id": f"net_{name}_{terminal}",
                    "style":  "solid",
                    "from_":  ("comp", name, terminal),
                    "to":     ("board", "xiao", pad),
                })

        # Serial-bus components
        if "serial" in comp and "pins" in comp.get("serial", {}):
            for terminal, pad in comp["serial"]["pins"].items():
                pad = str(pad)
                if pad in board_pads:
                    nets.append({
                        "net_id": f"net_{name}_{terminal}",
                        "style":  "solid",
                        "from_":  ("comp", name, terminal),
                        "to":     ("board", "xiao", pad),
                    })

        # LiPo charger HICHG / CHG pins
        if ctype == "lipo_charger":
            for yaml_key, terminal in [("pin_hichg", "hichg"), ("pin_chg", "chg")]:
                if yaml_key in comp:
                    pad = str(comp[yaml_key])
                    if pad in board_pads:
                        nets.append({
                            "net_id": f"net_{name}_{terminal}",
                            "style":  "solid",
                            "from_":  ("comp", name, terminal),
                            "to":     ("board", "xiao", pad),
                        })

        # ADC enable control line (component → component, dashed)
        if ctype == "adc_in" and "enable" in comp:
            en_name = comp["enable"]
            if en_name in comp_by_name:
                nets.append({
                    "net_id": f"net_{name}_enable_ctrl",
                    "style":  "dashed",
                    "from_":  ("comp", name, "enable"),
                    "to":     ("comp", en_name, "pin"),
                })

    return nets
