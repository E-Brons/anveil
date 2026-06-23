---
name: product-description-yaml-creation
description: Use this skill whenever the user wants to create or edit a product.yaml for an Anveil product. Triggers on: writing a product YAML, describing hardware components for a new product, adding or removing components from a product descriptor, or reviewing whether a product YAML is complete and valid. Also use it when the user asks about pin assignments, BOM completeness, or how to represent a specific component type in YAML.
---

# Product Description YAML Creation

## Core invariant

**Every component in the product's used BOM must appear in the YAML, with all its connection information.**

The YAML is the single source of truth for all three generators:
- CDG reads it to place and wire every component in the circuit diagram — it cannot draw a net it does not know about.
- MAG reads it to generate mock widgets for every component the user's code will interact with.
- BSG reads it to generate the board support package, including driver selection and pin initialisation.

The board definition file describes what a *dev-board* *can* do. The product YAML describes what *this product* actually *uses*. CDG cannot substitute one for the other.

## What goes in the YAML

Include **every component** that is:
- Electrically present in the product (it would appear on the production circuit diagram), **AND**
- Actively used by this product (not populated but unused, not deferred to a later phase)

This includes:
- User-wired external components (buttons, LEDs, buzzers, sensors)
- On-board fixed peripherals used by this product (on-board RGB LEDs, QSPI flash, USB connector, reset button, battery ADC)

This excludes:
- On-board peripherals explicitly not used in the product/phase
- Antennas, RF switch, etc. if the corresponding protocol logic (e.g. BLE) is out of scope

### DNP — Do Not Place

Components that are physically present on the dev-board but **not used in this product phase** must still appear in the YAML, marked `dnp: true`. They appear on the circuit diagram as reference (annotated DNP), remain ready to be activated in a future phase, and do not generate BSP drivers.

```yaml
- name: imu
  type: imu_6axis
  chip: LSM6DS3TR-C
  dnp: true
  serial:
    protocol: i2c
    pins:
      sda: INTERNAL_I2C_SDA
      scl: INTERNAL_I2C_SCL
  pin_int1: 6D_INT1
```

Typical DNP candidates on a dev-board: on-board IMU, PDM microphone, BLE antenna + RF switch (when BLE is out of scope), charge status LED (hardware-driven, no SW control).

## Pin fields

Every component needs enough connection information for CDG to draw its nets:
- **Single-pin components** use a flat `pin:` field. Use the CircuitPython `board.*` logical name where one exists (e.g. `LED_RED`, `BATTERY`, `RESET`), or the raw MCU pad name (e.g. `P0.14`) where no logical name exists.
- **Serial-bus components** (I2C, SPI, QSPI, UART, USB, PDM, I2S, …) use a `serial:` block with `protocol:` and `pins:`. The protocol name makes pin roles unambiguous — especially critical for high-density buses where bare pin names like `dp`/`dm` or `sio0`/`sio1` are meaningless without context:

  ```yaml
  serial:
    protocol: i2c       # or qspi, spi, uart, usb, pdm, i2s, …
    pins:
      sda: INTERNAL_I2C_SDA
      scl: INTERNAL_I2C_SCL
  ```

- **Components with both a bus and extra control pins** (e.g. IMU with interrupt) use `serial:` for the bus and a flat `pin_<signal>:` for each extra pin:

  ```yaml
  serial:
    protocol: i2c
    pins:
      sda: INTERNAL_I2C_SDA
      scl: INTERNAL_I2C_SCL
  pin_int1: 6D_INT1
  ```

- **On-board fixed peripherals** still need their pin fields — even if the connections are fixed on the PCB, CDG must read them from the YAML to draw the schematic. Use the board schematic as the authoritative source for pad assignments.

## YAML top-level structure

```yaml
product:
  name: <Human-readable product name>
  slug: <snake_case_identifier>
  version: "<semver>"
  sw_platform: <circuitpython | zephyr | arduino>

board:
  id: <board-id matching bsg-bsp-gen/boards/>

mcu:
  id: <mcu-id>
  vendor: <vendor>
  arch: <cortex-m4 | cortex-m0plus | xtensa | ...>

components:
  - name: <semantic name used in user code via Board.get()>
    type: <component type — see library below>
    # ... type-specific fields
```

## Component type reference

| Type | Key fields | Notes |
|------|-----------|-------|
| `button` | `pin`, `pull`, `active`, `debounce_ms` | Momentary input, event-driven |
| `switch` | `pin`, `pull`, `active` | Stable-state input, polled |
| `gp_input` | `pin`, `pull`, `active` | Raw digital input |
| `simple_led` | `pin`, `active`, `color` | Binary GP output; `color` drives mock widget |
| `dimmable_led` | `pin`, `active`, `color` | PWM output, 0–100% brightness |
| `active_piezo` | `pin`, `active` | Self-oscillating buzzer, GP output |
| `passive_piezo` | `pin` | Frequency-controlled buzzer, PWM output |
| `gp_output` | `pin`, `active` | Raw digital output |
| `adc_in` | `pin`, `enable` (ref to gp_output), `v_ref`, `divider`, `v_min`, `v_max` | Analog input with optional load-enable |
| `dac_out` | `pin` | Analog output (reserved on nRF52840) |
| `qspi_flash` | `chip`, `serial: {protocol: qspi, pins: {cs, sck, sio0–3}}` | On-board QSPI NOR flash |
| `usb_cdc` | `serial: {protocol: usb, pins: {dp, dm, vbus}}` | USB connector, file drop + serial console |
| `reset_button` | `pin` | Hardware reset — no BSP driver, CDG only |
| `lipo_charger` | `chip`, `pin_hichg`, `pin_chg` | Battery charger IC with current-select and status pins |
| `imu_6axis` | `chip`, `serial: {protocol: i2c, pins: {sda, scl}}`, `pin_int1` | 6-axis IMU |
| `pdm_microphone` | `chip`, `serial: {protocol: pdm, pins: {clk, data}}` | PDM digital microphone |
| `rf_switch` | `chip`, `pins: {rfc, rf1}` | RF antenna switch |
| `pcb_antenna` | `pin` | PCB trace antenna, fed from RF switch |

## Step-by-step process

1. **Identify the board and MCU** — fill in `board.id`, `mcu.id`, `mcu.vendor`, `mcu.arch`, `product.sw_platform`.
2. **Open the board schematic** — this is the authoritative source for pin assignments, net names, and the complete BOM.
3. **Walk the BOM** — for each component in the schematic BOM, decide: is it used in this product? If yes, add it to `components`. If present but deferred, add it with `dnp: true`.
4. **Assign semantic names** — names become the keys in user code (`Board.get("btn_bt")`). Choose names that reflect function, not hardware position.
5. **Fill in pin fields** — use CircuitPython logical names where they exist; fall back to raw MCU pad names (e.g. `P0.14`) from the schematic.
6. **Add `color` to every LED** — the mock renderer needs it to draw the correct widget colour.
7. **Double-check completeness** — re-scan the schematic. Every net that connects a used component to the MCU must be represented in the YAML.

---

## Validation checks

Run these three checks on every `product.yaml` before you finalise the document.

### Check 1 — No duplicate pin assignments

Every physical pin must appear at most once across the entire `components` list. Scan all `pin:` fields and every value inside `pins:` and `serial.pins` sub-objects together.

Example violation:
```yaml
- name: btn_tap_3
  type: button
  pin: D4             # P0.05

- name: led_bat_green
  type: simple_led
  pin: D4             # P0.05 — CONFLICT: same physical pin assigned twice
```

### Check 2 — Pin capability matches assigned function

Before assigning a pin, verify the MCU supports that function on that pin. Consult the MCU reference manual pin-function table and the board schematic.

| Function | Constraint on nRF52840 |
|----------|----------------------|
| `adc_in` | Must be an AIN-capable pin: AIN0–AIN7 = P0.02, P0.03, P0.04, P0.05, P0.28, P0.29, P0.30, P0.31 |
| `dimmable_led`, `passive_piezo` | Any GPIO supports PWM via nRF52840 PWM modules, but total simultaneous PWM channels are limited (4 modules × 4 channels). Verify no module is over-allocated. |
| `qspi_flash` | Fixed pins only: CS=P0.25, SCK=P0.21, SIO0=P0.20, SIO1=P0.24, SIO2=P0.22, SIO3=P0.23 |
| `usb_cdc` | Fixed pins only: D+=P0.12, D-=P0.11 |
| `button`, `switch`, `simple_led`, `gp_input`, `gp_output`, `active_piezo` | Any free GPIO |

### Check 3 — Minimal-residue pin assignment

General-purpose I/O (buttons, simple LEDs, `gp_output`) must be assigned to the plainest available pins — those with the fewest special capabilities — so that scarce-function pins are preserved for components that actually require them.

Assignment priority order:
1. **`adc_in`** — assign first; AIN-capable pins are a fixed, scarce set.
2. **`passive_piezo`, `dimmable_led`** — assign next; PWM channel count is bounded.
3. **`button`, `switch`, `simple_led`, `gp_input`, `gp_output`, `active_piezo`** — assign last; any remaining GPIO works.

Violation example: assigning a `button` to P0.31 (the only battery sense AIN7 pin) when plain GPIO pins are still free — permanently wastes the battery measurement capability.

---

## Validation exception process

The three checks above cover the common cases, but real hardware sometimes has legitimate design patterns that superficially look like violations. When a check produces a finding you believe is justified by hardware design:

1. **Explain the exception clearly** — state which check flagged it, what the hardware justification is, and why it is electrically safe.
2. **Ask the user to approve the exception** before accepting it.
3. **Document the exception inline in the YAML** as a comment so future readers understand why the rule appears to be violated.

Lean toward raising exceptions rather than silently accepting findings — a well-explained exception is far better than a silent rule break. If in doubt, flag it and ask.

### Known legitimate exception patterns

**Shared status-signal pin (Check 1 exception):** A hardware-driven output signal (e.g. a charger IC's `~CHG` line) may appear on both a `pin_chg:` field of the driver component AND as the `pin:` of an indicator LED. This is not a conflict — the MCU reads the signal as input-only; the LED is passively driven by the hardware source. Both components share the same net without contention.

```yaml
  - name: charger
    type: lipo_charger
    chip: BQ25101
    pin_chg: P0.17      # ~CHG net — MCU reads as input status

  - name: led_charge
    type: simple_led
    pin: P0.17          # same ~CHG net — hardware-driven by BQ25101, not MCU
    # EXCEPTION (Check 1): P0.17 appears on both charger and led_charge.
    # The BQ25101 drives this net; the MCU reads it; the LED is a passive indicator.
    # No GPIO contention — not a real conflict.
```

For any exception pattern not listed here, explain it fully and get explicit user approval before accepting it.
