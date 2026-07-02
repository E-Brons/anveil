#!/usr/bin/env python3
"""CDG — Circuit Diagram Generator.

Reads a product.yaml and emits a self-contained output directory:
  circuit-diagram.cddx   — OPC ZIP circuit document (circuit-diagram app format)
  components/            — symbol .xml files for each component type used
  render.sh              — render circuit-diagram.cddx to PNG via circuit-diagram-cli

Usage:
    python generate.py --yaml <product.yaml> --out <output_dir>
"""

import argparse
import pathlib

import yaml

from assets    import copy_symbols, write_render_script
from cddx      import emit_cddx_zip
from nets      import build_cn_maps, resolve_nets
from placement import auto_place
from rails     import inject_rails
from wires     import build_wires
from constants_mvp import BOARD_PAD_XY, SINGLE_PIN_TERMINAL, RIGHT_PADS


def _build_comp_pad_info(components):
    """Return ({name: y}, {name: side}) for each active component.

    side is "left" or "right" based on which MCU edge the component connects to.
    Uses the first available pad reference from the component's YAML fields.
    """
    comp_pad_y    = {}
    comp_pad_side = {}

    for comp in components:
        if comp.get("dnp"):
            continue
        name = comp["name"]
        pad  = None

        pin = comp.get("pin")
        if pin and str(pin) in BOARD_PAD_XY:
            pad = str(pin)

        if not pad:
            serial = comp.get("serial")
            if serial:
                pins = serial.get("pins", {})
                if pins:
                    first = next(iter(pins.values()))
                    if str(first) in BOARD_PAD_XY:
                        pad = str(first)

        if not pad:
            pin_hichg = comp.get("pin_hichg")
            if pin_hichg and str(pin_hichg) in BOARD_PAD_XY:
                pad = str(pin_hichg)

        if pad:
            comp_pad_y[name]    = BOARD_PAD_XY[pad][1]
            comp_pad_side[name] = "right" if pad in RIGHT_PADS else "left"

    return comp_pad_y, comp_pad_side


def main():
    parser = argparse.ArgumentParser(description="CDG — Circuit Diagram Generator")
    parser.add_argument("--yaml",  required=True, help="Path to product.yaml")
    parser.add_argument("--out",   required=True, help="Output directory")
    parser.add_argument("--debug", action="store_true",
                        help="Also write unzipped XML to <out>/debug/ for comparison with reference .cddx files")
    args = parser.parse_args()

    yaml_path = pathlib.Path(args.yaml)
    out_dir   = pathlib.Path(args.out)

    with open(yaml_path) as f:
        data = yaml.safe_load(f)

    product    = data["product"]
    components = data["components"]

    # Step 1: place real components on a two-sided, evenly-distributed layout.
    comp_pad_y, comp_pad_side = _build_comp_pad_info(components)
    placements = auto_place(components, comp_pad_y, comp_pad_side)

    # Step 2: resolve signal nets (MCU connections only).
    signal_nets = resolve_nets(components, {c["name"]: c for c in components})

    # Step 3: inject power rails and pull-up/down resistors.
    extra_nets, synthetics, synthetic_placements, rail_wires = inject_rails(
        signal_nets, components, placements
    )

    # Step 4: merge everything.
    all_components   = components + synthetics
    all_placements   = {**placements, **synthetic_placements}
    all_comp_by_name = {c["name"]: c for c in all_components}
    all_nets         = signal_nets + extra_nets

    comp_cns, board_cns = build_cn_maps(all_nets)
    wire_segments       = build_wires(all_nets, all_placements, all_comp_by_name)
    all_wire_segments   = wire_segments + rail_wires

    out_dir.mkdir(parents=True, exist_ok=True)
    cddx_path = out_dir / "circuit-diagram.cddx"
    emit_cddx_zip(cddx_path, product, all_components, all_placements,
                  comp_cns, board_cns, all_wire_segments, debug=args.debug)
    copy_symbols(all_components, out_dir)
    write_render_script(out_dir)

    active_nets = sum(1 for _, s, _ in all_nets if s == "solid")
    ctrl_nets   = sum(1 for _, s, _ in all_nets if s == "dashed")
    print(f"Wrote {cddx_path}")
    print(f"Done — {len(all_components)} components ({len(synthetics)} synthetic), "
          f"{active_nets} wiring nets, {ctrl_nets} control net(s).")
    print(f"Render:  bash {out_dir}/render.sh")


if __name__ == "__main__":
    main()
