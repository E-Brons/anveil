#!/usr/bin/env python3
"""DIG — DIY Instructions Generator.

Reads a product.yaml and emits a self-contained HTML+SVG assembly guide
at <out>/maker-guide/index.html.

Usage:
    python generate.py --yaml <product.yaml> --out <output_dir>
"""

import argparse
import pathlib
import sys

import yaml

# Allow running as: python generate.py  (from any directory)
# by injecting the source/ directory itself onto sys.path so sibling
# modules (wiring, svg, html) are importable without a package prefix.
_here = pathlib.Path(__file__).resolve().parent
if str(_here) not in sys.path:
    sys.path.insert(0, str(_here))

import wiring as _wiring
import svg    as _svg
import guide  as _html_gen


def main():
    parser = argparse.ArgumentParser(description="DIG — DIY Instructions Generator")
    parser.add_argument("--yaml", required=True, help="Path to product.yaml")
    parser.add_argument("--out",  required=True, help="Output directory")
    args = parser.parse_args()

    yaml_path = pathlib.Path(args.yaml)
    out_dir   = pathlib.Path(args.out)

    with open(yaml_path) as fh:
        data = yaml.safe_load(fh)

    product    = data["product"]
    board_id   = data.get("board", {}).get("id", "xiao-nrf52840-sense-plus")
    components = data["components"]
    comp_by_name = {c["name"]: c for c in components}

    # ── Derive wiring data ──────────────────────────────────────────────────
    board_pads = _wiring.load_board_pads(board_id)
    active     = [c for c in components if not c.get("dnp")]
    positions  = _wiring.auto_place(components)   # {comp_name: (col, row)}

    # Convert grid positions to pixel coordinates for the SVG renderer
    comp_indices = {}   # {comp_name: 0-based linear index among active}
    for i, comp in enumerate(active):
        comp_indices[comp["name"]] = i

    nets = _wiring.resolve_nets(components, board_pads, comp_by_name)

    # ── Assign wire colours ─────────────────────────────────────────────────
    wire_colors = _svg._assign_wire_colors(active)

    # ── Optional product photo ──────────────────────────────────────────────
    # Look for a product.png next to the YAML or under assets/user/images/
    photo_path = None
    for candidate in [
        yaml_path.parent.parent / "user" / "images" / "product.png",
        yaml_path.parent / "product.png",
    ]:
        if candidate.exists():
            photo_path = candidate
            break

    # ── Build HTML ──────────────────────────────────────────────────────────
    html_str = _html_gen.build_html(
        product, board_id, components, nets,
        board_pads, comp_indices, wire_colors,
        photo_path=photo_path,
    )

    out_path = out_dir / "maker-guide" / "index.html"
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(html_str, encoding="utf-8")
    print(f"Wrote {out_path}")

    active_nets = sum(1 for n in nets if n["style"] == "solid")
    ctrl_nets   = sum(1 for n in nets if n["style"] == "dashed")
    print(f"Done — {len(components)} components ({len(active)} active, "
          f"{len(components)-len(active)} DNP), "
          f"{active_nets} wiring nets, {ctrl_nets} control net(s).")


if __name__ == "__main__":
    main()
