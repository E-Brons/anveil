"""DIG — HTML page assembler.

Combines all SVG diagrams and data tables into a single self-contained
index.html with embedded CSS.  No external dependencies (stdlib only).
"""

import datetime
import html
import pathlib
import base64

import svg as _svg


# ---------------------------------------------------------------------------
# CSS
# ---------------------------------------------------------------------------

_CSS = """
*, *::before, *::after { box-sizing: border-box; margin: 0; padding: 0; }

:root {
  --brand:   #1E3A8A;
  --accent:  #E65100;
  --bg:      #F8FAFC;
  --surface: #FFFFFF;
  --border:  #CBD5E1;
  --text:    #1E293B;
  --muted:   #64748B;
  --warn:    #B45309;
  --ok:      #166534;
  font-family: system-ui, -apple-system, sans-serif;
  font-size: 14px;
  color: var(--text);
  background: var(--bg);
}

body { max-width: 1100px; margin: 0 auto; padding: 24px 20px 60px; }

/* ── Cover ── */
.cover {
  background: var(--brand);
  color: white;
  border-radius: 12px;
  padding: 40px 48px;
  margin-bottom: 40px;
  display: flex;
  gap: 40px;
  align-items: flex-start;
}
.cover-text h1 { font-size: 2rem; margin-bottom: 8px; }
.cover-text .subtitle { opacity: 0.75; font-size: 1rem; margin-bottom: 20px; }
.cover-meta { display: flex; flex-wrap: wrap; gap: 12px 32px; }
.cover-meta span { font-size: 0.85rem; opacity: 0.9; }
.cover-photo img { max-width: 200px; border-radius: 8px; border: 3px solid rgba(255,255,255,0.3); }

/* ── Sections ── */
section { margin-bottom: 40px; }
h2 {
  font-size: 1.25rem;
  color: var(--brand);
  border-bottom: 2px solid var(--brand);
  padding-bottom: 6px;
  margin-bottom: 16px;
}
h3 { font-size: 1rem; color: var(--text); margin-bottom: 8px; }

/* ── Checklist ── */
.checklist { list-style: none; padding: 0; }
.checklist li {
  padding: 7px 0 7px 32px;
  border-bottom: 1px solid var(--border);
  position: relative;
}
.checklist li::before {
  content: "☐";
  position: absolute; left: 0;
  font-size: 1.1rem; color: var(--muted);
}

/* ── Tables ── */
table { width: 100%; border-collapse: collapse; margin-bottom: 8px; }
th {
  background: var(--brand);
  color: white;
  text-align: left;
  padding: 8px 10px;
  font-size: 0.85rem;
}
td {
  padding: 7px 10px;
  border-bottom: 1px solid var(--border);
  font-size: 0.85rem;
  vertical-align: top;
}
tr:nth-child(even) td { background: #F1F5F9; }
.dnp td { color: var(--warn); font-style: italic; }
.chip { font-family: monospace; font-size: 0.8rem; color: var(--muted); }
.pin  { font-family: monospace; font-size: 0.8rem; }

/* ── Assembly Steps ── */
.step-grid {
  display: grid;
  grid-template-columns: 1fr;
  gap: 32px;
}
.step-card {
  background: var(--surface);
  border: 1px solid var(--border);
  border-radius: 10px;
  overflow: hidden;
  break-inside: avoid;
}
.step-header {
  display: flex;
  align-items: center;
  gap: 16px;
  padding: 14px 20px;
  border-bottom: 1px solid var(--border);
}
.step-num {
  width: 36px; height: 36px;
  border-radius: 50%;
  display: flex; align-items: center; justify-content: center;
  font-weight: bold; font-size: 1rem; color: white; flex-shrink: 0;
}
.step-title h3 { margin: 0 0 2px; }
.step-title .type-tag {
  font-size: 0.78rem; color: var(--muted);
  font-family: monospace;
}
.step-body {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 0;
}
@media (max-width: 720px) { .step-body { grid-template-columns: 1fr; } }
.step-diagram {
  padding: 16px;
  border-right: 1px solid var(--border);
  overflow-x: auto;
}
.step-diagram svg { max-width: 100%; height: auto; }
.step-info { padding: 16px 20px; }
.step-info .note {
  background: #FFF8E1;
  border-left: 4px solid #F59E0B;
  padding: 10px 14px;
  border-radius: 0 6px 6px 0;
  margin-bottom: 12px;
  font-size: 0.88rem;
  line-height: 1.5;
}
.wiring-table { margin-top: 10px; }
.wiring-table table { font-size: 0.82rem; }

/* ── Overview diagram ── */
.overview-wrap { overflow-x: auto; }
.overview-wrap svg { max-width: 100%; height: auto; }

/* ── Legend ── */
.legend-wrap { display: flex; gap: 32px; flex-wrap: wrap; align-items: flex-start; }
.legend-wrap svg { flex-shrink: 0; }

/* ── DNP list ── */
.dnp-list { list-style: none; padding: 0; }
.dnp-list li {
  padding: 6px 0 6px 24px;
  border-bottom: 1px solid var(--border);
  color: var(--warn);
  font-size: 0.88rem;
  position: relative;
}
.dnp-list li::before { content: "⊘"; position: absolute; left: 0; }

/* ── Smoke test ── */
.smoke-list { list-style: none; padding: 0; }
.smoke-list li {
  padding: 8px 0 8px 36px;
  border-bottom: 1px solid var(--border);
  position: relative;
  font-size: 0.9rem;
}
.smoke-list li::before {
  content: "☐";
  position: absolute; left: 0;
  font-size: 1.2rem; color: var(--ok);
}

/* ── Print ── */
@media print {
  body { max-width: none; padding: 12px; }
  .cover { break-after: page; }
  .step-card { break-inside: avoid; }
  section { break-inside: avoid; }
}
"""

# ---------------------------------------------------------------------------
# Per-type assembly notes  (replaces the old hardcoded TYPE_NOTES in CDG)
# ---------------------------------------------------------------------------

TYPE_NOTES = {
    "button": (
        "Tactile push-button switch. "
        "Connect one leg to the signal pin, the other leg to GND. "
        "Pull-up is enabled in firmware — button reads LOW when pressed."
    ),
    "simple_led": (
        "LED with a 330 Ω series resistor in-line. "
        "Connect anode (longer leg) through the resistor to the signal pin. "
        "Connect cathode (shorter leg) to GND."
    ),
    "passive_piezo": (
        "Passive piezo buzzer (requires PWM drive). "
        "Connect positive terminal to the signal pin, negative terminal to GND."
    ),
    "gp_output": (
        "GPIO output. Connect the pin to the target net / device input."
    ),
    "gp_input": (
        "GPIO input. Connect the pin to the source net / device output."
    ),
    "adc_in": (
        "Analog input. Connect the AIN line to the voltage divider midpoint. "
        "Ensure GND is shared. The enable (bat_load_en) line must be asserted "
        "before taking a reading."
    ),
    "qspi_flash": (
        "On-board QSPI Flash — factory fitted, no soldering required. "
        "Verify the six QSPI signals are connected on the schematic."
    ),
    "usb_cdc": (
        "USB Type-C connector — on-board, no external wiring. "
        "Used for UF2 flashing and CircuitPython serial console."
    ),
    "reset_button": (
        "On-board tactile reset button — factory fitted. "
        "Double-tap to enter UF2 bootloader mode."
    ),
    "lipo_charger": (
        "On-board LiPo charger IC (BQ25101) — factory fitted. "
        "Wire HICHG pad to select charge current (HIGH = 100 mA, LOW = 50 mA). "
        "CHG pad outputs active-LOW status (LOW = charging in progress)."
    ),
}


# ---------------------------------------------------------------------------
# HTML helpers
# ---------------------------------------------------------------------------

def _e(text):
    return html.escape(str(text))


def _color_dot(hex_color, size=12):
    return (
        f'<span style="display:inline-block;width:{size}px;height:{size}px;'
        f'border-radius:50%;background:{hex_color};vertical-align:middle;'
        f'margin-right:4px;border:1px solid #CBD5E1;"></span>'
    )


def _pin_cell(comp):
    parts = []
    if "pin" in comp:
        parts.append(str(comp["pin"]))
    for key in ("pin_hichg", "pin_chg", "pin_int1"):
        if key in comp:
            parts.append(f"{key[4:]}:{comp[key]}")
    if "serial" in comp and "pins" in comp.get("serial", {}):
        for k, v in comp["serial"]["pins"].items():
            parts.append(f"{k}:{v}")
    if "pins" in comp:
        for k, v in comp["pins"].items():
            parts.append(f"{k}:{v}")
    return ", ".join(parts) or "—"


# ---------------------------------------------------------------------------
# Section builders
# ---------------------------------------------------------------------------

def _cover_section(product, board_id, photo_b64=None):
    photo_html = ""
    if photo_b64:
        photo_html = (
            f'<div class="cover-photo">'
            f'<img src="data:image/png;base64,{photo_b64}" alt="Product photo"/>'
            f'</div>'
        )
    generated = datetime.date.today().isoformat()
    return f"""
<div class="cover">
  <div class="cover-text">
    <h1>{_e(product['name'])}</h1>
    <p class="subtitle">Dev-Board Assembly Guide</p>
    <div class="cover-meta">
      <span>📋 Version {_e(product.get('version', '0.1'))}</span>
      <span>🔧 Board: {_e(board_id)}</span>
      <span>📅 Generated: {generated}</span>
    </div>
  </div>
  {photo_html}
</div>
"""


def _tools_section():
    items = [
        "Soldering iron + solder (fine tip, ~350 °C)",
        "Flush cutters / wire snips",
        "Jumper wires (male-to-male, ~150 mm) — assorted colours",
        "330 Ω resistors × qty per LED count",
        "Breadboard or perfboard",
        "USB-C cable (for programming and power)",
        "Multimeter (continuity / voltage check)",
        "XIAO nRF52840 Sense+ development board",
    ]
    rows = "\n".join(f"  <li>{_e(item)}</li>" for item in items)
    return f"""
<section id="tools">
  <h2>1. Tools &amp; Materials</h2>
  <ul class="checklist">
{rows}
  </ul>
</section>
"""


def _orientation_section(board_pads):
    svg_str = _svg.board_orientation_svg(board_pads)
    return f"""
<section id="orientation">
  <h2>2. Board Orientation</h2>
  <p style="margin-bottom:12px;color:var(--muted);font-size:0.9rem;">
    Hold the board with the USB-C connector at the top.
    Left-edge pads (D0–BATTERY) are on your left; right-edge pads (RESET–PCB_ANT) are on your right.
  </p>
  <div class="overview-wrap">{svg_str}</div>
</section>
"""


def _bom_section(components, wire_colors):
    rows = []
    for comp in components:
        dnp_class = ' class="dnp"' if comp.get("dnp") else ""
        color_dot = ""
        if comp.get("color"):
            hex_c = _svg._LED_COLORS.get(comp["color"].lower(), "#94A3B8")
            color_dot = _color_dot(hex_c)

        notes = []
        if comp.get("color"):
            notes.append(f"{color_dot}{_e(comp['color'])}")
        if comp.get("chip"):
            notes.append(f'<span class="chip">{_e(comp["chip"])}</span>')
        if comp.get("dnp"):
            notes.append("<strong>DNP</strong>")

        rows.append(
            f'  <tr{dnp_class}>'
            f'<td><strong>{_e(comp["name"])}</strong></td>'
            f'<td class="chip">{_e(comp["type"])}</td>'
            f'<td>{"&nbsp;".join(notes) or "—"}</td>'
            f'<td class="pin">{_pin_cell(comp)}</td>'
            f'</tr>'
        )

    body = "\n".join(rows)
    return f"""
<section id="bom">
  <h2>3. Bill of Materials</h2>
  <table>
    <thead><tr><th>Name</th><th>Type</th><th>Notes / Colour</th><th>Pin(s)</th></tr></thead>
    <tbody>
{body}
    </tbody>
  </table>
</section>
"""


def _steps_section(active_components, all_nets, board_pads,
                   comp_indices, wire_colors, step_offset=4):
    """One card per active component — IKEA/LEGO style."""
    # Build a quick lookup: comp_name → its primary net
    primary_net = {}
    for net in all_nets:
        fr = net["from_"]
        if fr[0] == "comp" and fr[1] not in primary_net:
            primary_net[fr[1]] = net

    cards = []
    for step_i, comp in enumerate(active_components):
        step_n = step_offset + step_i
        color  = wire_colors.get(comp["name"], "#1E3A8A")
        net    = primary_net.get(comp["name"])
        idx    = comp_indices[comp["name"]]

        svg_str = _svg.step_svg(
            comp, idx, active_components, board_pads,
            comp_indices, net, step_n, wire_colors,
        )

        note_text = TYPE_NOTES.get(comp["type"], comp["type"])

        # Wiring rows for this step
        step_nets = [n for n in all_nets
                     if n["from_"][0] == "comp" and n["from_"][1] == comp["name"]]
        wire_rows = []
        for n in step_nets:
            fr = n["from_"]
            to = n["to"]
            style_tag = ' <em style="color:var(--muted)">(control)</em>' if n["style"] == "dashed" else ""
            to_str = f'{to[1]}.{to[2]}' if to[0] == "comp" else to[2]
            wire_rows.append(
                f'  <tr>'
                f'<td class="pin">{_e(fr[2])}</td>'
                f'<td>→</td>'
                f'<td class="pin">{_e(to_str)}{style_tag}</td>'
                f'</tr>'
            )
        wiring_html = ""
        if wire_rows:
            wiring_html = (
                '<div class="wiring-table">'
                '<table>'
                '<thead><tr><th>Terminal</th><th></th><th>XIAO Pad</th></tr></thead>'
                '<tbody>' + "\n".join(wire_rows) + '</tbody>'
                '</table></div>'
            )

        cards.append(f"""
<div class="step-card">
  <div class="step-header">
    <div class="step-num" style="background:{color}">{step_n}</div>
    <div class="step-title">
      <h3>{_e(comp['name'])}</h3>
      <span class="type-tag">{_e(comp['type'])}</span>
    </div>
  </div>
  <div class="step-body">
    <div class="step-diagram">{svg_str}</div>
    <div class="step-info">
      <div class="note">{_e(note_text)}</div>
      {wiring_html}
    </div>
  </div>
</div>""")

    body = "\n".join(cards)
    return f"""
<section id="assembly">
  <h2>4. Assembly Steps</h2>
  <p style="margin-bottom:20px;color:var(--muted);font-size:0.9rem;">
    Each step adds one component. Connect wires in the colour shown, then move to the next step.
  </p>
  <div class="step-grid">
{body}
  </div>
</section>
"""


def _overview_section(active_components, all_nets, board_pads,
                      comp_indices, wire_colors):
    ov_svg   = _svg.overview_svg(active_components, all_nets,
                                  board_pads, comp_indices, wire_colors)
    leg_svg  = _svg.legend_svg(active_components, wire_colors)
    return f"""
<section id="overview">
  <h2>5. Full Wiring Overview</h2>
  <div class="legend-wrap">
    <div class="overview-wrap">{ov_svg}</div>
    <div>{leg_svg}</div>
  </div>
</section>
"""


def _dnp_section(dnp_components):
    if not dnp_components:
        return ""
    items = []
    for comp in dnp_components:
        items.append(
            f'<li><strong>{_e(comp["name"])}</strong> '
            f'({_e(comp["type"])}) '
            + (f'— chip: <span class="chip">{_e(comp["chip"])}</span>' if comp.get("chip") else "")
            + " — do not populate in this build phase.</li>"
        )
    body = "\n".join(items)
    return f"""
<section id="dnp">
  <h2>6. Do Not Populate (DNP)</h2>
  <p style="margin-bottom:10px;color:var(--muted);font-size:0.9rem;">
    These components are present on the board but not used in this build phase.
    Leave them unpopulated.
  </p>
  <ul class="dnp-list">
{body}
  </ul>
</section>
"""


def _smoke_test_section(product_name):
    checks = [
        f"Connect USB-C cable to XIAO — green CHRG LED should light briefly.",
        "Open a serial terminal (e.g. <code>screen /dev/tty.usbmodem* 115200</code>) — "
        "CircuitPython REPL prompt should appear.",
        "Press each tactile button in turn — verify firmware debounce (no double-triggers).",
        "Drive each LED pin HIGH — confirm the correct LED lights at the expected colour.",
        "Trigger the buzzer PWM — confirm audible tone.",
        "Read the battery ADC — confirm a reasonable voltage (3.0 – 4.2 V range).",
        "Inspect all solder joints with a loupe — no bridges, cold joints, or missing resistors.",
    ]
    items = "\n".join(f"  <li>{c}</li>" for c in checks)
    return f"""
<section id="smoke-test">
  <h2>7. Smoke Test Checklist</h2>
  <p style="margin-bottom:10px;color:var(--muted);font-size:0.9rem;">
    Power on the assembled <strong>{_e(product_name)}</strong> for the first time.
    Work through these checks in order before running application code.
  </p>
  <ul class="smoke-list">
{items}
  </ul>
</section>
"""


# ---------------------------------------------------------------------------
# Top-level page builder
# ---------------------------------------------------------------------------

def build_html(product, board_id, components, all_nets, board_pads,
               comp_indices, wire_colors, photo_path=None):
    """Assemble and return the full self-contained HTML string."""
    active  = [c for c in components if not c.get("dnp")]
    dnp_lst = [c for c in components if c.get("dnp")]

    # Embed product photo if available
    photo_b64 = None
    if photo_path and pathlib.Path(photo_path).exists():
        with open(photo_path, "rb") as fh:
            photo_b64 = base64.b64encode(fh.read()).decode()

    parts = [f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8"/>
  <meta name="viewport" content="width=device-width, initial-scale=1.0"/>
  <title>{_e(product['name'])} — Maker Guide</title>
  <style>{_CSS}</style>
</head>
<body>
"""]

    parts.append(_cover_section(product, board_id, photo_b64))
    parts.append(_tools_section())
    parts.append(_orientation_section(board_pads))
    parts.append(_bom_section(components, wire_colors))
    parts.append(_steps_section(active, all_nets, board_pads,
                                comp_indices, wire_colors, step_offset=4))
    parts.append(_overview_section(active, all_nets, board_pads,
                                   comp_indices, wire_colors))
    parts.append(_dnp_section(dnp_lst))
    parts.append(_smoke_test_section(product["name"]))

    parts.append("</body>\n</html>\n")
    return "".join(parts)
