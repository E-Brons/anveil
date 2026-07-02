"""CDG rails — inject power rail connections and pull-up/down resistors.

inject_rails() augments the signal net list and returns:
  extra_nets           — additional (net_id, style, [endpoints]) entries
                         Rail nets use style="rail" so build_wires skips them.
  synthetics           — synthetic component dicts (resistors, rail symbols)
  synthetic_placements — {comp_name: (x, y)} for all synthetic components
  rail_wires           — (x1,y1,x2,y2,wtype) segments for the horizontal
                         VCC/GND bus bars and their vertical stubs

Power architecture:
  - ONE shared VCC rail at y=VCC_RAIL_Y with a single power_vcc symbol.
    All VCC-connected terminals (RAIL_TERMINALS vcc, pull-up R.a, series R.a)
    join this one net → one cn-id for the whole 3V3 bus.
  - ONE shared GND rail at y=GND_RAIL_Y with a single power_gnd symbol.
    All GND-connected terminals join this one net.
  - VCC_5V (VBUS) keeps individual power symbols (different voltage, one conn).
  - Pull-up/down resistors are placed as vertical stubs directly above/below
    the signal terminal; their far ends connect to the shared rail net.
  - Series-R connections (e.g. LED anode → R → VCC) use the same stub style.
  - VCC/GND stubs are routed via dedicated trunk lanes (POWER_TRUNK_*_X) so
    they never cross the horizontal signal wires.
"""

from constants_mvp import (
    TERMINAL_OFFSETS,
    RAIL_TERMINALS,
    PULL_SIGNAL_TERMINAL,
    SERIES_R_RAIL_TERMINALS,
    TERMINAL_OFFSETS_V,
    RESISTOR_SZ,
    VCC_POWER_SZ,
    GND_POWER_SZ,
    DEFAULT_PULL_R,
    VCC_RAIL_Y,
    GND_RAIL_Y,
    BOARD_X,
    VCC_TRUNK_LEFT_X,
    GND_TRUNK_LEFT_X,
    VCC_TRUNK_RIGHT_X,
    GND_TRUNK_RIGHT_X,
)

_RAIL_WIRE_GAP = 10   # px between component terminal and power symbol (vcc_5v only)
_PULL_R_GAP    = 5    # px gap between pull resistor b and signal terminal

# Fixed X for the shared rail power symbols (left edge of canvas).
_RAIL_SYM_X = 40


def _trunk_stubs(positions, trunk_x, rail_y, wtype, up=True):
    """Comb-style wires: per-component horizontal stub to trunk_x, one trunk vertical.

    up=True  → rail is above components (VCC): trunk vertical goes up to rail_y.
    up=False → rail is below components (GND): trunk vertical goes down to rail_y.
    """
    segs = []
    if not positions:
        return segs
    for tx, ty in positions:
        if tx != trunk_x:
            segs.append((min(tx, trunk_x), ty, max(tx, trunk_x), ty, wtype))
    if up:
        max_ty = max(ty for _, ty in positions)
        segs.append((trunk_x, rail_y, trunk_x, max_ty, wtype))
    else:
        min_ty = min(ty for _, ty in positions)
        segs.append((trunk_x, min_ty, trunk_x, rail_y, wtype))
    return segs


def inject_rails(signal_nets, components, placements):
    """Return (extra_nets, synthetics, synthetic_placements, rail_wires).

    Also mutates signal_nets in place to append pull resistor endpoints.
    """
    synthetics           = []
    synthetic_placements = {}
    extra_nets           = []
    rail_wires           = []  # direct wire segments for bus bars + stubs

    # VCC / GND endpoint collections (for consolidated rail nets).
    vcc_eps = []   # ("comp", name, terminal) endpoints joining VCC rail net
    gnd_eps = []
    vcc_pos = []   # (x, y) canvas positions of VCC-connected terminals
    gnd_pos = []

    net_by_endpoint = {}
    for net in signal_nets:
        for ep in net[2]:
            net_by_endpoint[ep] = net

    r_counter = [0]  # mutable counter shared across all resistor creation sites

    def _make_resistor(name, value=None, rail="vcc"):
        r_counter[0] += 1
        return {
            "name":         name,
            "type":         "resistor",
            "value":        value if value is not None else DEFAULT_PULL_R,
            "_ref":         f"R{r_counter[0]}",
            "_orientation": "v",
            "_synthetic":   True,
            "_rail":        rail,
        }

    for comp in components:
        if comp.get("dnp"):
            continue

        name   = comp["name"]
        ctype  = comp["type"]
        cx, cy = placements.get(name, (50, 50))
        offsets = TERMINAL_OFFSETS.get(ctype, {})

        # ---- 1. Secondary rail terminal connections -------------------------
        for terminal, rail in RAIL_TERMINALS.get(ctype, []):
            if terminal not in offsets:
                continue
            dx, dy = offsets[terminal]
            tx, ty = cx + dx, cy + dy

            if rail == "vcc":
                vcc_eps.append(("comp", name, terminal))
                vcc_pos.append((tx, ty))

            elif rail == "gnd":
                gnd_eps.append(("comp", name, terminal))
                gnd_pos.append((tx, ty))

            else:  # vcc_5v — keep individual symbol (different voltage)
                sym_name = f"_pwr_{name}_{terminal}"
                sym_sz   = VCC_POWER_SZ
                sym_x    = tx
                sym_y    = ty - _RAIL_WIRE_GAP - sym_sz
                synthetics.append({
                    "name":         sym_name,
                    "type":         "power_vcc",
                    "_orientation": "v",
                    "_synthetic":   True,
                    "_rail":        rail,
                })
                synthetic_placements[sym_name] = (sym_x, sym_y)
                extra_nets.append((
                    f"net_{sym_name}",
                    "solid",
                    [("comp", name, terminal), ("comp", sym_name, "pwr")],
                ))

        # ---- 2. Pull-up / pull-down resistors (vertical stub) --------------
        pull = comp.get("pull")
        if pull and ctype in PULL_SIGNAL_TERMINAL:
            sig_term = PULL_SIGNAL_TERMINAL[ctype]
            if sig_term not in offsets:
                continue

            sdx, sdy = offsets[sig_term]
            stx, sty = cx + sdx, cy + sdy

            r_name = f"_R_{name}_pull"

            if pull == "up":
                # R placed vertically ABOVE signal terminal.
                # a at top (→ VCC rail), b at bottom (→ signal terminal).
                r_x, r_y = stx, sty - RESISTOR_SZ

                synthetics.append(_make_resistor(r_name, rail="vcc"))
                synthetic_placements[r_name] = (r_x, r_y)

                sig_ep = ("comp", name, sig_term)
                if sig_ep in net_by_endpoint:
                    net_by_endpoint[sig_ep][2].append(("comp", r_name, "b"))
                else:
                    extra_nets.append((f"net_{r_name}_sig", "solid",
                        [("comp", name, sig_term), ("comp", r_name, "b")]))

                vcc_eps.append(("comp", r_name, "a"))
                vcc_pos.append((r_x, r_y))   # TERMINAL_OFFSETS_V a = (0,0)

            else:  # pull == "down"
                # R placed vertically BELOW signal terminal.
                # a at top (→ signal terminal), b at bottom (→ GND rail).
                r_x, r_y = stx, sty

                synthetics.append(_make_resistor(r_name, rail="gnd"))
                synthetic_placements[r_name] = (r_x, r_y)

                sig_ep = ("comp", name, sig_term)
                if sig_ep in net_by_endpoint:
                    net_by_endpoint[sig_ep][2].append(("comp", r_name, "a"))
                else:
                    extra_nets.append((f"net_{r_name}_sig", "solid",
                        [("comp", name, sig_term), ("comp", r_name, "a")]))

                gnd_eps.append(("comp", r_name, "b"))
                gnd_pos.append((r_x, r_y + RESISTOR_SZ))  # b = (0, RESISTOR_SZ)

        # ---- 3. Series-R rail connections (component terminal → R → VCC) ---
        for terminal, rail in SERIES_R_RAIL_TERMINALS.get(ctype, []):
            if terminal not in offsets:
                continue
            dx, dy = offsets[terminal]
            tx, ty = cx + dx, cy + dy

            r_name = f"_R_{name}_{terminal}_series"
            r_x, r_y = tx, ty - RESISTOR_SZ   # R vertically above terminal

            synthetics.append(_make_resistor(r_name, rail=rail))
            synthetic_placements[r_name] = (r_x, r_y)

            # Component terminal ↔ R.b (same position, share cn-id via net)
            extra_nets.append((f"net_{r_name}_term", "solid",
                [("comp", name, terminal), ("comp", r_name, "b")]))

            if rail == "vcc":
                vcc_eps.append(("comp", r_name, "a"))
                vcc_pos.append((r_x, r_y))   # a at (0,0) from placement

    # ---- Build consolidated VCC rail ----------------------------------------
    if vcc_eps:
        vcc_sym_y = VCC_RAIL_Y - VCC_POWER_SZ   # pwr terminal at VCC_RAIL_Y
        synthetics.append({
            "name":         "_rail_vcc",
            "type":         "power_vcc",
            "_orientation": "v",
            "_synthetic":   True,
            "_rail":        "vcc",
        })
        synthetic_placements["_rail_vcc"] = (_RAIL_SYM_X, vcc_sym_y)

        extra_nets.append(("net_rail_vcc", "rail",
            [("comp", "_rail_vcc", "pwr")] + vcc_eps))

        # Trunk routing: horizontal stubs to lane, then one trunk vertical.
        left_vcc  = [(tx, ty) for tx, ty in vcc_pos if tx < BOARD_X]
        right_vcc = [(tx, ty) for tx, ty in vcc_pos if tx >= BOARD_X]

        rail_wires += _trunk_stubs(left_vcc,  VCC_TRUNK_LEFT_X,  VCC_RAIL_Y, "vcc", up=True)
        rail_wires += _trunk_stubs(right_vcc, VCC_TRUNK_RIGHT_X, VCC_RAIL_Y, "vcc", up=True)

        # Horizontal bus wire from power symbol to rightmost trunk used.
        trunk_xs = [_RAIL_SYM_X]
        if left_vcc:  trunk_xs.append(VCC_TRUNK_LEFT_X)
        if right_vcc: trunk_xs.append(VCC_TRUNK_RIGHT_X)
        rail_wires.append((_RAIL_SYM_X, VCC_RAIL_Y, max(trunk_xs), VCC_RAIL_Y, "vcc"))

    # ---- Build consolidated GND rail ----------------------------------------
    if gnd_eps:
        gnd_sym_y = GND_RAIL_Y   # pwr terminal at GND_RAIL_Y (symbol hangs below)
        synthetics.append({
            "name":         "_rail_gnd",
            "type":         "power_gnd",
            "_orientation": "v",
            "_synthetic":   True,
            "_rail":        "gnd",
        })
        synthetic_placements["_rail_gnd"] = (_RAIL_SYM_X, gnd_sym_y)

        extra_nets.append(("net_rail_gnd", "rail",
            [("comp", "_rail_gnd", "pwr")] + gnd_eps))

        # Trunk routing: horizontal stubs to lane, then one trunk vertical.
        left_gnd  = [(tx, ty) for tx, ty in gnd_pos if tx < BOARD_X]
        right_gnd = [(tx, ty) for tx, ty in gnd_pos if tx >= BOARD_X]

        rail_wires += _trunk_stubs(left_gnd,  GND_TRUNK_LEFT_X,  GND_RAIL_Y, "gnd", up=False)
        rail_wires += _trunk_stubs(right_gnd, GND_TRUNK_RIGHT_X, GND_RAIL_Y, "gnd", up=False)

        # Horizontal bus wire from power symbol to rightmost trunk used.
        trunk_xs = [_RAIL_SYM_X]
        if left_gnd:  trunk_xs.append(GND_TRUNK_LEFT_X)
        if right_gnd: trunk_xs.append(GND_TRUNK_RIGHT_X)
        rail_wires.append((_RAIL_SYM_X, GND_RAIL_Y, max(trunk_xs), GND_RAIL_Y, "gnd"))

    return extra_nets, synthetics, synthetic_placements, rail_wires
