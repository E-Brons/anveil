# CDG Agent Brief — Circuit Diagram Generator
**Date:** 2026-06-23 | **Board:** XIAO nRF52840 Sense Plus

## Your role
Build `cdg-circuit-diagram-gen/` (CDDX component symbol library + generator script), run the generator against the product YAML, and produce a circuit diagram + PDF maker guide under `examples/2026_06_23_mvp/assets/circuit-diagram/`.

## Read these files first
1. `examples/2026_06_23_mvp/assets/schema/product.yaml` — canonical input; every component (including DNP) gets a circuit symbol
2. `docs/plans/2026_06_23_mvp_plan.md` §5 Phase 1 (CDG spec), §6 (directory layout)
3. `docs/sw-architecture.md` — CDG diagram

## What CDG produces

From `product.yaml`:
1. **`circuit-diagram.cddx`** — CDDX XML schematic (all components placed and wired)
2. **`maker-guide.pdf`** — human-readable wiring reference (reportlab)

## CDDX XML format

Use circuit-diagram.org's document namespace. Fetch the schema with WebFetch from `https://github.com/circuitdiagram/circuitdiagram` to get the exact format. If unavailable, use the self-consistent XML structure below.

### Component symbol definition file (e.g. `components/button/button.cddx`)
```xml
<?xml version="1.0" encoding="utf-8"?>
<component xmlns="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/component/xml"
           name="button" version="1.0" author="Anveil">
  <terminals>
    <terminal id="pin_a" edge="start"/>
    <terminal id="pin_b" edge="end"/>
  </terminals>
  <symbol width="80" height="30">
    <line x1="0"  y1="15" x2="25" y2="15"/>
    <rect x="25" y="5"  width="30" height="20"/>
    <text x="40" y="2"  anchor="middle">BTN</text>
    <line x1="55" y1="15" x2="80" y2="15"/>
  </symbol>
</component>
```

### Circuit file (`circuit-diagram.cddx`)
```xml
<?xml version="1.0" encoding="utf-8"?>
<circuit xmlns="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/document"
         version="1.1" product-name="Steering Wheel Drum Pad" product-version="0.1">
  <canvas width="1600" height="1000"/>
  <component-library base="./components"/>

  <components>
    <instance id="btn_bt" type="button" x="50" y="100" dnp="false">
      <label>btn_bt</label>
      <terminals>
        <terminal id="pin_a" x="50"  y="115"/>
        <terminal id="pin_b" x="130" y="115"/>
      </terminals>
    </instance>
    <!-- DNP components marked dnp="true" -->
    <instance id="imu" type="imu_6axis" x="50" y="700" dnp="true">
      <label>imu [DNP]</label>
      ...
    </instance>
    <!-- XIAO board outline in the right half -->
    <instance id="xiao" type="board" model="xiao-nrf52840-sense-plus" x="900" y="50"/>
  </components>

  <nets>
    <net id="D0">
      <pin component="btn_bt" terminal="pin_b"/>
      <pin component="xiao"   pad="D0"/>
    </net>
    <!-- one <net> per logical connection -->
  </nets>
</circuit>
```

### XIAO board symbol (`boards/xiao-nrf52840-sense-plus/xiao.cddx`)
Represents the XIAO as a rectangular block with labeled pads for every net used in product.yaml:
D0–D12, LED_RED, LED_GREEN, LED_BLUE, BATTERY, RESET, P0.13, P0.14, P0.17,
USB_D+, USB_D-, VBUS, P0.20–P0.25 (QSPI), INTERNAL_I2C_SDA, INTERNAL_I2C_SCL, P1.00, P0.16.

## Component types → terminal names

| YAML type | Terminals |
|-----------|-----------|
| `button` | pin_a, pin_b |
| `simple_led` | anode, cathode |
| `passive_piezo` | positive, negative |
| `gp_output` | pin |
| `gp_input` | pin |
| `adc_in` | ain, gnd (+ enable optional) |
| `qspi_flash` | cs, sck, sio0, sio1, sio2, sio3, vcc, gnd |
| `usb_cdc` | dp, dm, vbus, gnd |
| `reset_button` | pin, gnd |
| `lipo_charger` | hichg, chg, vbat, gnd |
| `imu_6axis` | sda, scl, int1, vcc, gnd |
| `pdm_microphone` | clk, data, vcc, gnd |
| `rf_switch` | rfc, rf1 |
| `pcb_antenna` | feed |

## Net wiring rules

- Single-pin components (`pin:` field): connect terminal `pin` (or `pin_a`/`pin_b` for through-components like button) to the XIAO pad matching the `pin:` value.
- Serial-bus components (`serial.pins`): one net per role (e.g. `sda`, `scl`), connecting terminal → XIAO pad.
- `enable:` on `adc_in` references another component by name — draw a dashed control line.
- DNP components: included in CDDX with `dnp="true"` attribute; no net connections drawn for them.

## Auto-placement layout

Divide the canvas horizontally: components on the left (x < 800), XIAO board on the right (x ≈ 900).
Group components top-to-bottom by type: buttons → LEDs → buzzer → power (bat_load_en, battery) → on-board fixed (flash, usb, reset, charger) → DNP.
Each component occupies an 80×40 px cell; groups separated by 20 px gap.

## generate.py interface

```bash
python source/generate.py --yaml <path/to/product.yaml> --out <output_dir>
```

### Logic
1. Parse product.yaml (pyyaml).
2. Load each component's CDDX symbol from `components/<type>/<type>.cddx`.
3. Place components using the layout rules above.
4. Compute terminal positions from component x/y + symbol geometry.
5. Build net list from YAML pin assignments.
6. Emit `<out>/circuit-diagram.cddx` (well-formed XML).
7. Generate `<out>/maker-guide.pdf` with reportlab (sections below).

### Maker Guide PDF sections
1. **Title page** — product name, version, date
2. **BOM table** — columns: Name | Type | Notes/Color | Pin(s)
3. **Wiring table** — columns: Component | Terminal | XIAO Pad
4. **Assembly notes** — one line per component: placement instruction
5. **Final page** — "See circuit-diagram.cddx for full schematic"

Use reportlab's `SimpleDocTemplate` + `Table` + `Paragraph` — no external images needed.

## Run the generator
```bash
pip install pyyaml reportlab
python cdg-circuit-diagram-gen/source/generate.py \
  --yaml examples/2026_06_23_mvp/assets/schema/product.yaml \
  --out examples/2026_06_23_mvp/assets/circuit-diagram
```

## Verify
- Generator exits 0
- `examples/2026_06_23_mvp/assets/circuit-diagram/circuit-diagram.cddx` is well-formed XML (`python -c "import xml.etree.ElementTree as ET; ET.parse('...')"`)
- `examples/2026_06_23_mvp/assets/circuit-diagram/maker-guide.pdf` exists and is non-empty
- Number of `<instance>` elements in CDDX equals number of components in product.yaml (including DNP)
