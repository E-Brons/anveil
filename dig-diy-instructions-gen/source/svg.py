"""DIG — SVG scene builders.

Generates inline SVG strings for:
  - The XIAO board outline with labeled pads
  - Per-component assembly step diagrams (one component + its wire highlighted)
  - Full wiring overview diagram (all components + all wires)

All coordinates are in the SVG "user unit" space (1 unit ≈ 1 px at 96 dpi).
The board is drawn at a fixed scale (BOARD_SCALE) so pad labels remain legible.
"""

import html as _stdlib_html

# ---------------------------------------------------------------------------
# Layout constants
# ---------------------------------------------------------------------------

# Board canvas (board symbol is 240×870 raw units; scale ×1.5 for legibility)
BOARD_SCALE  = 1.5
BOARD_RAW_W  = 240
BOARD_RAW_H  = 870
BOARD_W      = int(BOARD_RAW_W * BOARD_SCALE)   # 360
BOARD_H      = int(BOARD_RAW_H * BOARD_SCALE)   # 1305

# Board position within the SVG viewport (leave room for components on the left)
BOARD_SVG_X  = 320
BOARD_SVG_Y  = 30

# Component column layout (components drawn to the left of the board)
COMP_COL_X   = 30    # left edge of component box column
COMP_W       = 220   # component box width
COMP_H       = 36    # component box height
COMP_GAP     = 8     # gap between component boxes
COMP_START_Y = 30    # top-most component box Y

# Wire routing: components connect from their right edge to the board pad
WIRE_ELBOW_X = BOARD_SVG_X - 20   # x-coord of the vertical segment of an L-route

# Colour palette for wire assignment (cycles if more components than colours)
_WIRE_PALETTE = [
    "#E53935",  # red
    "#43A047",  # green
    "#1E88E5",  # blue
    "#FB8C00",  # orange
    "#8E24AA",  # purple
    "#00ACC1",  # cyan
    "#F4511E",  # deep-orange
    "#6D4C41",  # brown
    "#546E7A",  # blue-grey
    "#F9A825",  # amber
    "#00897B",  # teal
    "#3949AB",  # indigo
]

# Map LED color names to hex
_LED_COLORS = {
    "red":    "#E53935",
    "green":  "#43A047",
    "blue":   "#1E88E5",
    "yellow": "#FDD835",
    "purple": "#8E24AA",
    "white":  "#ECEFF1",
    "orange": "#FB8C00",
}

# ---------------------------------------------------------------------------
# Low-level SVG helpers
# ---------------------------------------------------------------------------

def _esc(text):
    return _stdlib_html.escape(str(text))


def _svg_open(width, height, extra_attrs=""):
    return (
        f'<svg xmlns="http://www.w3.org/2000/svg" '
        f'width="{width}" height="{height}" viewBox="0 0 {width} {height}" '
        f'{extra_attrs}>'
    )


def _rect(x, y, w, h, rx=4, fill="#F1F5F9", stroke="#475569", stroke_w=1.5, extra=""):
    return (
        f'<rect x="{x}" y="{y}" width="{w}" height="{h}" rx="{rx}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_w}" {extra}/>'
    )


def _line(x1, y1, x2, y2, stroke="#475569", stroke_w=2, dash="", extra=""):
    dash_attr = f'stroke-dasharray="{dash}"' if dash else ""
    return (
        f'<line x1="{x1}" y1="{y1}" x2="{x2}" y2="{y2}" '
        f'stroke="{stroke}" stroke-width="{stroke_w}" {dash_attr} {extra}/>'
    )


def _text(x, y, content, anchor="middle", font_size=11, fill="#1E293B",
          font_weight="normal", extra=""):
    return (
        f'<text x="{x}" y="{y}" text-anchor="{anchor}" font-size="{font_size}" '
        f'fill="{fill}" font-family="monospace" font-weight="{font_weight}" {extra}>'
        f'{_esc(content)}</text>'
    )


def _circle(cx, cy, r, fill="#1E3A8A", stroke="white", stroke_w=1.5):
    return (
        f'<circle cx="{cx}" cy="{cy}" r="{r}" '
        f'fill="{fill}" stroke="{stroke}" stroke-width="{stroke_w}"/>'
    )


def _badge(cx, cy, number, color="#1E3A8A"):
    """Numbered circular callout badge."""
    parts = [_circle(cx, cy, 11, fill=color)]
    parts.append(_text(cx, cy + 4, str(number), font_size=10,
                       fill="white", font_weight="bold"))
    return "".join(parts)


# ---------------------------------------------------------------------------
# Board outline
# ---------------------------------------------------------------------------

def _pad_svg_pos(pad_raw_x, pad_raw_y):
    """Convert raw pad coords to SVG coords."""
    return (
        BOARD_SVG_X + int(pad_raw_x * BOARD_SCALE),
        BOARD_SVG_Y + int(pad_raw_y * BOARD_SCALE),
    )


def board_outline_svg(board_pads, highlight_pads=None, dimmed=False):
    """Return SVG <g> string for the XIAO board outline with labeled pads.

    highlight_pads: set of pad names to highlight (yellow dot + bold label)
    dimmed: if True, render the board at reduced opacity (for step diagrams)
    """
    highlight_pads = highlight_pads or set()
    opacity = "0.25" if dimmed else "1.0"
    parts = [f'<g opacity="{opacity}">']

    # Board body
    parts.append(_rect(
        BOARD_SVG_X, BOARD_SVG_Y, BOARD_W, BOARD_H,
        rx=8, fill="#E8F5E9", stroke="#1B5E20", stroke_w=2,
    ))

    # USB-C notch at top-center (orientation indicator)
    notch_w, notch_h = 40, 12
    notch_x = BOARD_SVG_X + BOARD_W // 2 - notch_w // 2
    parts.append(_rect(notch_x, BOARD_SVG_Y - notch_h + 2,
                       notch_w, notch_h, rx=3,
                       fill="#90A4AE", stroke="#455A64", stroke_w=1.5))
    parts.append(_text(BOARD_SVG_X + BOARD_W // 2, BOARD_SVG_Y - 2,
                       "USB-C ▲", font_size=9, fill="#455A64"))

    # Board label
    parts.append(_text(BOARD_SVG_X + BOARD_W // 2, BOARD_SVG_Y + 18,
                       "XIAO nRF52840 Sense+", font_size=12,
                       fill="#1B5E20", font_weight="bold"))

    # Pad dots and labels
    for pad_name, (rx, ry) in board_pads.items():
        px, py = _pad_svg_pos(rx, ry)
        is_left = (rx == 0)
        highlighted = pad_name in highlight_pads

        dot_color  = "#FDD835" if highlighted else "#1E3A8A"
        dot_radius = 6 if highlighted else 4
        label_fill = "#E65100" if highlighted else "#1B5E20"
        lw         = "bold" if highlighted else "normal"
        label_x    = px - 10 if is_left else px + 10
        anchor     = "end"   if is_left else "start"

        parts.append(_circle(px, py, dot_radius, fill=dot_color, stroke="white"))
        parts.append(_text(label_x, py + 4, pad_name,
                           anchor=anchor, font_size=9,
                           fill=label_fill, font_weight=lw))

    parts.append("</g>")
    return "".join(parts)


# ---------------------------------------------------------------------------
# Component boxes
# ---------------------------------------------------------------------------

def _comp_box_y(index):
    """Y coordinate of the top of component box at 0-based index."""
    return COMP_START_Y + index * (COMP_H + COMP_GAP)


def _comp_right_mid(index):
    """Right-edge midpoint of component box at index."""
    return (COMP_COL_X + COMP_W, _comp_box_y(index) + COMP_H // 2)


def component_box_svg(comp, index, wire_color, dimmed=False, step_number=None):
    """Return SVG <g> for a single component box.

    comp        : component dict from product.yaml
    index       : 0-based position in the active component list
    wire_color  : hex colour string
    dimmed      : render at low opacity (for other-component steps)
    step_number : if set, draw a step-number badge
    """
    opacity = "0.18" if dimmed else "1.0"
    by = _comp_box_y(index)
    cx = COMP_COL_X + COMP_W // 2

    # Box background — use LED colour when available
    box_fill = "#FFFFFF"
    if not dimmed and comp.get("color") and comp["color"] in _LED_COLORS:
        c = _LED_COLORS[comp["color"]]
        box_fill = c + "33"  # 20% alpha hex
    box_stroke = wire_color if not dimmed else "#94A3B8"

    parts = [f'<g opacity="{opacity}">']
    parts.append(_rect(COMP_COL_X, by, COMP_W, COMP_H,
                       fill=box_fill, stroke=box_stroke, stroke_w=2 if not dimmed else 1))

    # Component name (top line)
    parts.append(_text(cx, by + 13, comp["name"], font_size=11,
                       font_weight="bold" if not dimmed else "normal"))

    # Type + pin (bottom line)
    pin_str = str(comp.get("pin", ""))
    subtitle = comp["type"] + (f" → {pin_str}" if pin_str else "")
    parts.append(_text(cx, by + 26, subtitle, font_size=9, fill="#475569"))

    parts.append("</g>")

    # Badge drawn outside the dimmed group so it stays visible
    if step_number is not None and not dimmed:
        bx, by2 = COMP_COL_X - 14, by + COMP_H // 2
        parts.append(_badge(bx, by2, step_number, color=wire_color))

    return "".join(parts)


# ---------------------------------------------------------------------------
# Wire routing
# ---------------------------------------------------------------------------

def wire_svg(comp_index, pad_name, board_pads, wire_color, dashed=False):
    """Return SVG path for an L-shaped wire: component → board pad.

    Routes: component right-edge → elbow X → board pad.
    """
    cx, cy = _comp_right_mid(comp_index)
    pad_raw = board_pads.get(pad_name)
    if pad_raw is None:
        return ""
    px, py = _pad_svg_pos(*pad_raw)

    dash = "6 3" if dashed else ""
    sw   = 2.5
    # Horizontal leg from component right edge to elbow
    path  = _line(cx, cy, WIRE_ELBOW_X, cy, stroke=wire_color, stroke_w=sw, dash=dash)
    # Vertical leg from cy to pad y
    path += _line(WIRE_ELBOW_X, cy, WIRE_ELBOW_X, py, stroke=wire_color, stroke_w=sw, dash=dash)
    # Horizontal leg from elbow to board pad
    path += _line(WIRE_ELBOW_X, py, px, py, stroke=wire_color, stroke_w=sw, dash=dash)
    # Dot at pad end
    path += _circle(px, py, 5, fill=wire_color, stroke="white", stroke_w=1)
    return path


def comp_to_comp_wire_svg(from_index, to_index, wire_color):
    """Return SVG path for a dashed component→component control wire."""
    fx, fy = _comp_right_mid(from_index)
    tx, ty = _comp_right_mid(to_index)
    # Route via a fixed x offset to the right of both boxes
    mid_x = COMP_COL_X + COMP_W + 24
    path  = _line(fx, fy, mid_x, fy, stroke=wire_color, stroke_w=2, dash="6 3")
    path += _line(mid_x, fy, mid_x, ty, stroke=wire_color, stroke_w=2, dash="6 3")
    path += _line(mid_x, ty, tx, ty, stroke=wire_color, stroke_w=2, dash="6 3")
    return path


# ---------------------------------------------------------------------------
# Full scene builders
# ---------------------------------------------------------------------------

def _assign_wire_colors(active_components):
    """Return {comp_name: hex_color} respecting LED color where available."""
    colors = {}
    palette_i = 0
    for comp in active_components:
        led_color = comp.get("color", "").lower()
        if led_color in _LED_COLORS:
            colors[comp["name"]] = _LED_COLORS[led_color]
        else:
            colors[comp["name"]] = _WIRE_PALETTE[palette_i % len(_WIRE_PALETTE)]
            palette_i += 1
    return colors


def _svg_height(n_components):
    """Total SVG height needed for n_components component boxes + board."""
    comp_area = COMP_START_Y + n_components * (COMP_H + COMP_GAP) + 30
    board_area = BOARD_SVG_Y + BOARD_H + 30
    return max(comp_area, board_area)


def board_orientation_svg(board_pads):
    """Full-width board orientation diagram (no components, all pads labeled)."""
    w = BOARD_SVG_X + BOARD_W + 60
    h = BOARD_SVG_Y + BOARD_H + 30
    parts = [_svg_open(w, h)]
    parts.append(board_outline_svg(board_pads))
    # Legend
    parts.append(_text(BOARD_SVG_X + BOARD_W // 2, h - 10,
                       "USB-C connector faces UP — align board with label above",
                       font_size=10, fill="#455A64"))
    parts.append("</svg>")
    return "".join(parts)


def step_svg(comp, comp_index, all_active, board_pads, comp_indices,
             net, step_number, wire_colors):
    """SVG for one assembly step: highlighted component + its wire; rest dimmed.

    comp         : the component being assembled in this step
    comp_index   : its 0-based position in the active list
    all_active   : list of all active (non-DNP) components
    board_pads   : {pad_name: (rx, ry)}
    comp_indices : {comp_name: index}
    net          : net dict (from resolve_nets) for this component, or None
    step_number  : int step badge
    wire_colors  : {comp_name: hex_color}
    """
    n = len(all_active)
    w = BOARD_SVG_X + BOARD_W + 60
    h = _svg_height(n)

    # Highlight pads for this step
    highlight_pads = set()
    if net:
        if net["to"][0] == "board":
            highlight_pads.add(net["to"][2])
        if net["from_"][0] == "board":
            highlight_pads.add(net["from_"][2])

    color = wire_colors.get(comp["name"], "#1E3A8A")
    parts = [_svg_open(w, h)]

    # Board (dimmed if highlighting a specific pad)
    parts.append(board_outline_svg(board_pads,
                                   highlight_pads=highlight_pads,
                                   dimmed=False))

    # All component boxes
    for other in all_active:
        idx     = comp_indices[other["name"]]
        is_this = (other["name"] == comp["name"])
        parts.append(component_box_svg(
            other, idx,
            wire_colors.get(other["name"], "#94A3B8"),
            dimmed=not is_this,
            step_number=step_number if is_this else None,
        ))

    # Wire for this component only
    if net:
        fr = net["from_"]
        to = net["to"]
        dashed = (net["style"] == "dashed")
        if to[0] == "board":
            parts.append(wire_svg(comp_index, to[2], board_pads, color, dashed))
        elif fr[0] == "board":
            parts.append(wire_svg(comp_index, fr[2], board_pads, color, dashed))
        elif to[0] == "comp":
            # component→component (control net): draw between the two boxes
            to_idx = comp_indices.get(to[1])
            if to_idx is not None:
                parts.append(comp_to_comp_wire_svg(comp_index, to_idx, color))

    parts.append("</svg>")
    return "".join(parts)


def overview_svg(all_active, all_nets, board_pads, comp_indices, wire_colors):
    """Full wiring overview: all components + all wires."""
    n = len(all_active)
    w = BOARD_SVG_X + BOARD_W + 60
    h = _svg_height(n)

    parts = [_svg_open(w, h)]
    parts.append(board_outline_svg(board_pads))

    for comp in all_active:
        idx   = comp_indices[comp["name"]]
        color = wire_colors.get(comp["name"], "#94A3B8")
        parts.append(component_box_svg(comp, idx, color, dimmed=False))

    for net in all_nets:
        fr     = net["from_"]
        to     = net["to"]
        dashed = (net["style"] == "dashed")
        if fr[0] == "comp":
            idx   = comp_indices.get(fr[1])
            color = wire_colors.get(fr[1], "#94A3B8")
            if idx is None:
                continue
            if to[0] == "board":
                parts.append(wire_svg(idx, to[2], board_pads, color, dashed))
            elif to[0] == "comp":
                to_idx = comp_indices.get(to[1])
                if to_idx is not None:
                    parts.append(comp_to_comp_wire_svg(idx, to_idx, color))

    parts.append("</svg>")
    return "".join(parts)


def legend_svg(active_components, wire_colors):
    """Small colour-key legend strip."""
    sw = 200
    row_h = 22
    h = 10 + len(active_components) * row_h + 10
    parts = [_svg_open(sw, h)]
    for i, comp in enumerate(active_components):
        y = 10 + i * row_h
        color = wire_colors.get(comp["name"], "#94A3B8")
        parts.append(_rect(8, y + 4, 14, 14, rx=3, fill=color, stroke="none"))
        parts.append(_text(28, y + 15, comp["name"], anchor="start",
                           font_size=11, fill="#1E293B"))
    parts.append("</svg>")
    return "".join(parts)
