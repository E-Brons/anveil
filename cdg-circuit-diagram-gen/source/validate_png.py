#!/usr/bin/env python3
"""CDG PNG Validator — structural validation of the rendered circuit diagram.

The circuit-diagram-cli renderer produces black-on-white PNG output.
All checks therefore operate on luminance / line-geometry, not wire color.

Checks:
  1. Image rendered (non-blank).
  2. Component region has content (symbols visible on left side).
  3. Long horizontal wires present (component ↔ MCU connections).
  4. Short vertical stubs present in component column (power-symbol rail connections).
  5. MCU board symbol visible (large box in right half of image).

Exit 0 = PASS, 1 = FAIL.

Usage:
    python validate_png.py <circuit.png>
"""

import argparse
import pathlib
import sys

try:
    import numpy as np
    from PIL import Image
except ImportError:
    print("ERROR: pip install Pillow numpy")
    sys.exit(1)

# Canvas is 3000×2000.  Power symbols live in the leftmost ~COMP_START_X pixels.
COMP_REGION_X   = 500    # component symbols occupy x < COMP_REGION_X
MCU_REGION_X    = 1500   # MCU box starts somewhere around x > MCU_REGION_X
DARK_THRESHOLD  = 200    # pixel value below this counts as "dark"
LONG_WIRE_PX    = 300    # minimum dark pixels in a row to call it a long wire
VERT_STUB_PX    = 3      # minimum dark pixels in a column inside comp region to count


def _dark(arr):
    """Boolean mask of dark pixels (works on grayscale 2-D array)."""
    return arr < DARK_THRESHOLD


def validate(png_path):
    issues = []

    img = Image.open(png_path).convert("L")   # grayscale
    px  = np.array(img, dtype=np.uint8)
    h, w = px.shape

    dark = _dark(px)

    # 1. Non-blank
    non_white_frac = dark.sum() / dark.size
    if non_white_frac < 0.002:
        issues.append(
            f"Image appears blank ({non_white_frac*100:.3f}% dark pixels) — "
            "circuit may not have rendered."
        )

    # 2. Component region has content (symbols on left side)
    comp_col_x = min(COMP_REGION_X, w)
    comp_dark  = dark[:, :comp_col_x].sum()
    if comp_dark < 200:
        issues.append(
            f"Component region (x < {comp_col_x}) appears empty — "
            "component symbols may not be placed."
        )

    # 3. Long horizontal wires (component ↔ MCU)
    row_dark_counts = dark.sum(axis=1)
    long_wire_rows  = (row_dark_counts >= LONG_WIRE_PX).sum()
    if long_wire_rows < 3:
        issues.append(
            f"Too few rows with long horizontal wires ({long_wire_rows} rows ≥ "
            f"{LONG_WIRE_PX} dark px) — component-to-MCU connections may be missing."
        )

    # 4. Short vertical stubs in component column (VCC/GND power symbols hang
    #    above/below each component's rail terminal as short vertical segments).
    comp_region   = dark[:, :comp_col_x]
    col_dark_comp = comp_region.sum(axis=0)
    vert_stub_cols = (col_dark_comp >= VERT_STUB_PX).sum()
    if vert_stub_cols < 5:
        issues.append(
            f"Too few active columns in component region ({vert_stub_cols}) — "
            "power-rail stub wires (VCC/GND symbols) may be missing."
        )

    # 5. MCU board symbol visible (large rectangular box in right half)
    mcu_col_x   = min(MCU_REGION_X, w)
    mcu_region  = dark[:, mcu_col_x:]
    mcu_dark    = mcu_region.sum()
    if mcu_dark < 500:
        issues.append(
            f"MCU region (x > {mcu_col_x}) appears empty — "
            "XIAO board symbol may be missing."
        )

    return issues


def main():
    parser = argparse.ArgumentParser(description="CDG PNG Validator")
    parser.add_argument("png", help="Path to rendered circuit PNG")
    args   = parser.parse_args()

    path = pathlib.Path(args.png)
    if not path.exists():
        print(f"ERROR: {path} not found")
        sys.exit(1)

    issues = validate(path)
    if issues:
        print("VALIDATION FAILED:")
        for issue in issues:
            print(f"  ✗ {issue}")
        sys.exit(1)
    else:
        print("VALIDATION PASSED: circuit diagram PNG appears structurally valid.")
        print("  ✓ Image rendered (non-blank)")
        print("  ✓ Component symbols present (left region)")
        print("  ✓ Long horizontal wires present (component ↔ MCU)")
        print("  ✓ Power-rail stub wires visible (VCC/GND symbols)")
        print("  ✓ MCU board symbol present (right region)")


if __name__ == "__main__":
    main()
