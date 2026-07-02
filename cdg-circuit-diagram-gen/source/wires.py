"""CDG wire routing — compute cosmetic wire segments for the circuit document.

Wires are cosmetic-only in circuit-diagram; logical connectivity is carried by
shared cn-ids. Without wires the renderer draws components as isolated islands
even though the netlist is electrically correct.

Strategy: L-shaped routing per net — one vertical segment from the component
terminal downward/upward to the board pad's y-row, then one horizontal segment
to the pad's x-column (component side first, then horizontal at pad height).

Each segment is returned as (x1, y1, x2, y2, wire_type) so the CDDX emitter
can apply the IC diagram color convention.
"""

from constants_mvp import BOARD_PAD_XY, TERMINAL_OFFSETS, WIRE_COLOR


def _terminal_xy(ctype, terminal, cx, cy, orientation="h"):
    """Return (x, y) of a component terminal, respecting orientation."""
    if orientation == "v":
        from constants_mvp import TERMINAL_OFFSETS_V
        if ctype in TERMINAL_OFFSETS_V:
            dx, dy = TERMINAL_OFFSETS_V[ctype].get(terminal, (0, 0))
            return cx + dx, cy + dy
    dx, dy = TERMINAL_OFFSETS.get(ctype, {}).get(terminal, (0, 0))
    return cx + dx, cy + dy


def _lroute(x1, y1, x2, y2):
    """Return up to two (x1,y1,x2,y2) rectilinear segments for an L-shaped route.

    Routes vertical at x1 first (component side), then horizontal at y2 (pad height).
    This prevents all vertical segments from piling up at the MCU board edge.
    """
    segs = []
    if y1 != y2:
        segs.append((x1, min(y1, y2), x1, max(y1, y2)))  # vertical at x1 (component side)
    if x1 != x2:
        segs.append((min(x1, x2), y2, max(x1, x2), y2))  # horizontal at y2 (pad height)
    return segs


def _classify_wire(net_name, style, endpoints, comp_by_name):
    """Return a WIRE_COLOR key for this net."""
    if style == "dashed":
        return "control"

    for ep_type, ep_name, ep_terminal in endpoints:
        if ep_type == "comp":
            ctype = comp_by_name.get(ep_name, {}).get("type", "")
            rail  = comp_by_name.get(ep_name, {}).get("_rail", "")
            if ctype == "power_gnd":
                return "gnd"
            if ctype == "power_vcc" or ctype == "resistor" and rail == "vcc":
                return "vcc"
            if ctype == "adc_in" and ep_terminal in ("ain", "gnd", "enable"):
                return "signal_analog"
        if ep_type == "board" and ep_name == "xiao":
            if ep_terminal == "VBUS":
                return "vcc_5v"
            if ep_terminal == "BATTERY":
                return "signal_analog"

    # Check resistor rail type (pull-up nets share cn with MCU signal)
    for ep_type, ep_name, _ in endpoints:
        if ep_type == "comp":
            rail = comp_by_name.get(ep_name, {}).get("_rail", "")
            if rail == "gnd":
                return "gnd"
            if rail in ("vcc", "vcc_5v"):
                return rail

    return "signal_digital"


def build_wires(nets, placements, comp_by_name):
    """Return list of (x1, y1, x2, y2, wire_type) absolute wire segments."""
    segments = []

    for net_name, style, endpoints in nets:
        if style == "rail":
            continue  # rail wires are generated directly by inject_rails
        wtype = _classify_wire(net_name, style, endpoints, comp_by_name)

        coords = []
        for ep_type, ep_name, ep_terminal in endpoints:
            if ep_type == "board":
                xy = BOARD_PAD_XY.get(ep_terminal)
                if xy:
                    coords.append(xy)
            else:
                comp = comp_by_name.get(ep_name)
                if comp:
                    cx, cy = placements.get(ep_name, (0, 0))
                    orientation = comp.get("_orientation", "h")
                    coords.append(_terminal_xy(comp["type"], ep_terminal, cx, cy, orientation))

        # Star routing from coords[0] to every other coordinate.
        if len(coords) >= 2:
            for other_xy in coords[1:]:
                for seg in _lroute(*coords[0], *other_xy):
                    segments.append((*seg, wtype))

    return segments
