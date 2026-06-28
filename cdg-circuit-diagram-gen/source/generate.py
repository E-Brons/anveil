#!/usr/bin/env python3
"""CDG — Circuit Diagram Generator.

Reads a product.yaml and emits a circuit-diagram.cddx schematic.
Maker Guide generation lives in mgg-maker-guide-gen/.

Usage:
    python generate.py --yaml <product.yaml> --out <output_dir>
"""

import argparse
import pathlib
import xml.etree.ElementTree as ET  # used only for building/emitting output XML

import defusedxml.ElementTree as SafeET  # used for parsing all input CDDX files
import yaml

CANVAS_W, CANVAS_H = 1600, 1000
BOARD_X,  BOARD_Y  = 900,  50
CELL_W,   CELL_H   = 80,   40
GROUP_GAP = 20

CDG_ROOT = pathlib.Path(__file__).parent.parent

COMP_NS = "http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/component/xml"
DOC_NS  = "http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/document"

# Placement order: active non-fixed types first, then fixed on-board, DNP last.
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

# Which terminal to use when a component has a single "pin:" field.
# NOTE: mgg-maker-guide-gen/source/wiring.py carries a parallel copy of this
# mapping — keep them in sync when adding new component types.
SINGLE_PIN_TERMINAL = {
    "button":        "pin_a",
    "simple_led":    "anode",
    "passive_piezo": "positive",
    "gp_output":     "pin",
    "gp_input":      "pin",
    "adc_in":        "ain",
    "reset_button":  "pin",
}


# ---------------------------------------------------------------------------
# Symbol / board metadata loaders
# ---------------------------------------------------------------------------

def load_symbol_meta(type_name):
    """Return (width, height, {terminal_id: (rx, ry)}) for a component type."""
    path = CDG_ROOT / "components" / type_name / f"{type_name}.cddx"
    tree = SafeET.parse(str(path))
    root = tree.getroot()
    sym = root.find(f"{{{COMP_NS}}}symbol")
    w = int(sym.get("width", 80))
    h = int(sym.get("height", 30))
    terminals = {}
    for t in root.findall(f"{{{COMP_NS}}}terminals/{{{COMP_NS}}}terminal"):
        tid = t.get("id")
        tx  = int(t.get("x", 0))
        ty  = int(t.get("y", h // 2))
        terminals[tid] = (tx, ty)
    return w, h, terminals


def load_board_pads():
    """Return {pad_name: (abs_x, abs_y)} offset by BOARD_X/BOARD_Y."""
    path = CDG_ROOT / "boards" / "xiao-nrf52840-sense-plus" / "xiao.cddx"
    tree = SafeET.parse(str(path))
    root = tree.getroot()
    pads = {}
    for p in root.findall(f"{{{COMP_NS}}}pads/{{{COMP_NS}}}pad"):
        name = p.get("name")
        rx   = int(p.get("x", 0))
        ry   = int(p.get("y", 0))
        pads[name] = (BOARD_X + rx, BOARD_Y + ry)
    return pads


# ---------------------------------------------------------------------------
# Auto-placement
# ---------------------------------------------------------------------------

def auto_place(components):
    """Return {comp_name: (x, y)} using the brief's layout rules."""
    active = [c for c in components if not c.get("dnp")]
    dnp    = [c for c in components if c.get("dnp")]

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
    if dnp:
        groups.append(dnp)

    placements = {}
    x, y = 30, 30
    for grp in groups:
        for comp in grp:
            placements[comp["name"]] = (x, y)
            y += CELL_H
            if y + CELL_H > CANVAS_H - 30:
                y = 30
                x += CELL_W + 20
        y += GROUP_GAP
        if y + CELL_H > CANVAS_H - 30:
            y = 30
            x += CELL_W + 20

    return placements


# ---------------------------------------------------------------------------
# Net resolution
# ---------------------------------------------------------------------------

def resolve_nets(components, board_pads, comp_by_name):
    """Return list of (net_id, style, [endpoint, ...]).

    Endpoint is one of:
      ("comp",  comp_name, terminal_id)
      ("board", "xiao",    pad_name)
    """
    nets = []

    for comp in components:
        name  = comp["name"]
        ctype = comp["type"]
        dnp   = comp.get("dnp", False)

        if dnp:
            continue

        # Single-pin components -----------------------------------------------
        if "pin" in comp and ctype in SINGLE_PIN_TERMINAL:
            pad_name = str(comp["pin"])
            terminal = SINGLE_PIN_TERMINAL[ctype]
            if pad_name in board_pads:
                nets.append((
                    f"net_{name}_{terminal}",
                    "solid",
                    [("comp", name, terminal), ("board", "xiao", pad_name)],
                ))

        # Serial-bus components -----------------------------------------------
        if "serial" in comp and "pins" in comp.get("serial", {}):
            for terminal, pad_name in comp["serial"]["pins"].items():
                pad_name = str(pad_name)
                if pad_name in board_pads:
                    nets.append((
                        f"net_{name}_{terminal}",
                        "solid",
                        [("comp", name, terminal), ("board", "xiao", pad_name)],
                    ))

        # LiPo charger: pin_hichg / pin_chg -----------------------------------
        if ctype == "lipo_charger":
            for yaml_key, terminal in [("pin_hichg", "hichg"), ("pin_chg", "chg")]:
                if yaml_key in comp:
                    pad_name = str(comp[yaml_key])
                    if pad_name in board_pads:
                        nets.append((
                            f"net_{name}_{terminal}",
                            "solid",
                            [("comp", name, terminal), ("board", "xiao", pad_name)],
                        ))

        # ADC enable control line (dashed component→component) ----------------
        if ctype == "adc_in" and "enable" in comp:
            en_name = comp["enable"]
            if en_name in comp_by_name:
                nets.append((
                    f"net_{name}_enable_ctrl",
                    "dashed",
                    [("comp", name, "enable"), ("comp", en_name, "pin")],
                ))

    return nets


# ---------------------------------------------------------------------------
# CDDX emitter
# ---------------------------------------------------------------------------

def emit_cddx(out_path, product, components, placements, nets, sym_meta):
    ET.register_namespace("", DOC_NS)

    circuit = ET.Element(f"{{{DOC_NS}}}circuit", {
        "version":         "1.1",
        "product-name":    product["name"],
        "product-version": str(product.get("version", "0.1")),
    })

    ET.SubElement(circuit, f"{{{DOC_NS}}}canvas",
                  width=str(CANVAS_W), height=str(CANVAS_H))
    ET.SubElement(circuit, f"{{{DOC_NS}}}component-library",
                  base="./components")

    comps_el = ET.SubElement(circuit, f"{{{DOC_NS}}}components")

    # XIAO board instance
    board_el = ET.SubElement(comps_el, f"{{{DOC_NS}}}instance", {
        "id":    "xiao",
        "type":  "board",
        "model": "xiao-nrf52840-sense-plus",
        "x":     str(BOARD_X),
        "y":     str(BOARD_Y),
        "dnp":   "false",
    })
    ET.SubElement(board_el, f"{{{DOC_NS}}}label").text = "XIAO nRF52840 Sense+"

    # Component instances
    for comp in components:
        cname = comp["name"]
        ctype = comp["type"]
        dnp   = comp.get("dnp", False)
        cx, cy = placements.get(cname, (50, 50))

        inst = ET.SubElement(comps_el, f"{{{DOC_NS}}}instance", {
            "id":   cname,
            "type": ctype,
            "x":    str(cx),
            "y":    str(cy),
            "dnp":  "true" if dnp else "false",
        })
        label_txt = f"{cname} [DNP]" if dnp else cname
        ET.SubElement(inst, f"{{{DOC_NS}}}label").text = label_txt

        if ctype in sym_meta:
            _, _, term_map = sym_meta[ctype]
            terms_el = ET.SubElement(inst, f"{{{DOC_NS}}}terminals")
            for tid, (rx, ry) in term_map.items():
                ET.SubElement(terms_el, f"{{{DOC_NS}}}terminal", {
                    "id": tid,
                    "x":  str(cx + rx),
                    "y":  str(cy + ry),
                })

    # Nets
    nets_el = ET.SubElement(circuit, f"{{{DOC_NS}}}nets")
    for net_id, style, endpoints in nets:
        attrs = {"id": net_id}
        if style != "solid":
            attrs["style"] = style
        net_el = ET.SubElement(nets_el, f"{{{DOC_NS}}}net", attrs)
        for ep in endpoints:
            if ep[0] == "board":
                ET.SubElement(net_el, f"{{{DOC_NS}}}pin",
                              component=ep[1], pad=ep[2])
            else:
                ET.SubElement(net_el, f"{{{DOC_NS}}}pin",
                              component=ep[1], terminal=ep[2])

    try:
        ET.indent(circuit, space="  ")
    except AttributeError:
        pass  # Python < 3.9 — emit without indentation

    out_path.parent.mkdir(parents=True, exist_ok=True)
    tree = ET.ElementTree(circuit)
    tree.write(str(out_path), encoding="utf-8", xml_declaration=True)


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    parser = argparse.ArgumentParser(description="CDG — Circuit Diagram Generator")
    parser.add_argument("--yaml", required=True, help="Path to product.yaml")
    parser.add_argument("--out",  required=True, help="Output directory")
    args = parser.parse_args()

    yaml_path = pathlib.Path(args.yaml)
    out_dir   = pathlib.Path(args.out)

    with open(yaml_path) as f:
        data = yaml.safe_load(f)

    product      = data["product"]
    components   = data["components"]
    comp_by_name = {c["name"]: c for c in components}

    # Load symbol metadata for every unique component type
    sym_meta = {}
    for comp in components:
        ctype = comp["type"]
        if ctype not in sym_meta:
            sym_path = CDG_ROOT / "components" / ctype / f"{ctype}.cddx"
            if sym_path.exists():
                sym_meta[ctype] = load_symbol_meta(ctype)
            else:
                print(f"Warning: no symbol file for type '{ctype}' — terminals omitted")

    board_pads = load_board_pads()
    placements = auto_place(components)
    nets       = resolve_nets(components, board_pads, comp_by_name)

    cddx_path = out_dir / "circuit-diagram.cddx"
    emit_cddx(cddx_path, product, components, placements, nets, sym_meta)
    print(f"Wrote {cddx_path}")

    active_nets = sum(1 for _, s, _ in nets if s == "solid")
    ctrl_nets   = sum(1 for _, s, _ in nets if s == "dashed")
    print(f"Done — {len(components)} components, {active_nets} wiring nets, "
          f"{ctrl_nets} control net(s).")


if __name__ == "__main__":
    main()
