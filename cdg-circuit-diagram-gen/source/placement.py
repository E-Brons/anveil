"""CDG placement — auto-layout for components on the circuit canvas.

Two-sided layout:
  - Components connecting to MCU left pads  → left  of MCU (x ≈ COMP_START_X)
  - Components connecting to MCU right pads → right of MCU (x ≈ COMP_RIGHT_X)

Each side is sorted by MCU pad Y then distributed evenly across the usable
vertical space (between VCC and GND rails).  A gentle horizontal gradient
(gradual alignment) staggers components so they trace a diagonal rather than
a rigid vertical column.
"""

from constants_mvp import (
    CANVAS_H, COMP_START_X, COMP_RIGHT_X,
    VCC_RAIL_Y, GND_RAIL_Y,
    GRAD_RANGE_LEFT, GRAD_RANGE_RIGHT,
)

# DNP components are placed in a separate column to the far right of the MCU.
_DNP_X = COMP_RIGHT_X + 360


def auto_place(components, comp_pad_y=None, comp_pad_side=None):
    """Return {comp_name: (x, y)}.

    comp_pad_y    — {name: y}          MCU pad Y for each active component
    comp_pad_side — {name: "left"|"right"}  which side of the MCU
    """
    if comp_pad_y is None:
        comp_pad_y = {}
    if comp_pad_side is None:
        comp_pad_side = {}

    real   = [c for c in components if not c.get("_synthetic")]
    active = [c for c in real if not c.get("dnp")]
    dnp    = [c for c in real if c.get("dnp")]

    left_comps  = [c for c in active if comp_pad_side.get(c["name"], "left") != "right"]
    right_comps = [c for c in active if comp_pad_side.get(c["name"]) == "right"]

    left_comps.sort(key=lambda c: comp_pad_y.get(c["name"], CANVAS_H // 2))
    right_comps.sort(key=lambda c: comp_pad_y.get(c["name"], CANVAS_H // 2))

    usable_top = VCC_RAIL_Y + 80
    usable_bot = GND_RAIL_Y - 80

    placements = {}

    def spread(comps, base_x, grad):
        n = len(comps)
        for i, comp in enumerate(comps):
            frac = i / (n - 1) if n > 1 else 0.5
            # Use the actual MCU pad Y so signal wires are straight horizontal.
            # Fall back to even distribution for components without a known pad.
            y = comp_pad_y.get(comp["name"],
                               int(usable_top + frac * (usable_bot - usable_top)))
            x = int(base_x + frac * grad)
            placements[comp["name"]] = (x, y)

    spread(left_comps,  COMP_START_X,  GRAD_RANGE_LEFT)
    spread(right_comps, COMP_RIGHT_X,  GRAD_RANGE_RIGHT)

    for i, comp in enumerate(dnp):
        placements[comp["name"]] = (_DNP_X, usable_top + i * 80)

    return placements
