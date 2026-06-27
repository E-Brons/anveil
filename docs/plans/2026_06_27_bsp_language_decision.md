# Decision Brief — BSP Language Architecture: C drivers under a CircuitPython app

> Status: **Decided** · Date: 2026-06-27 (updated same day)
> Triggered by: pivot-to-C discussion; see git log for context.

## Context

The MVP BSG (`bsg-bsp-gen/`) shipped **pure-Python drivers** (`components/<type>/driver/<type>.py`,
using `digitalio`/`pwmio`/`analogio`) deployed by rsyncing `.py` files to CIRCUITPY.
That contradicts the project's own design docs:

- `docs/vision.md` (BSP section): "Written in **C** for performance and direct hardware access …
  exposes the same Python interface … via CircuitPython bindings."
- `docs/sw-architecture.md` tech table: **BSP implementation = C** ("Direct hardware access,
  performance, ISR support"); **BSP Python bindings = CircuitPython native C modules**. Project
  tree specifies each component as `driver/` (**C source**) + `binding/` (**Python binding**).

So the Python drivers were an **MVP shortcut**, not the intended architecture. This brief was
prompted by four concerns:

1. Python sprawl is confusing — hard to tell what layer a driver belongs to.
2. C enables genuine on-hardware debugging (DoH); Python does not.
3. Distrust that an interpreter can meet low-latency / ISR real-time demands.
4. **Driver unit-testability on host:** Python drivers cannot run as debuggable executables on the
   Mac — the only way to debug them is to flash to hardware. C drivers with a PAL (see below) can
   be compiled natively and stepped through in gdb/lldb without a board.

A repo scan confirmed **no C / firmware-build / native-module infrastructure exists yet** — the
C design is documented intent only.

---

## The key reframing: language is chosen *per layer*, not globally

"C BSP" does **not** force "C application." There are three independent layers:

| Layer | Responsibility | Language |
|---|---|---|
| **Driver** | DMA, status-register polling, ISRs, timing-critical work | **C** |
| **Binding** | Expose a C driver as a Python object (`Board.get("buzzer").Start(440)` → C) | C glue + Python-visible API |
| **Application** | Product logic; runs on the on-device CircuitPython interpreter | **Python** (host-independent) |

"Drivers are C" and "app is Python that also runs on the mock" are simultaneously true. This is
exactly the `driver/` + `binding/` split the architecture doc already specifies, and it is why the
host-independence concern (a C app that can't run on the Python mock) is **avoided**.

---

## Three debug tiers, not two

This is the strongest unconditional argument for C drivers — it holds regardless of whether
latency turns out to be a real problem.

| Debug tier | Pure-Python BSP (current) | C drivers + PAL |
|---|---|---|
| **Application logic** | ✅ Python mock on Mac | ✅ Python mock on Mac (unchanged) |
| **Driver logic** | ❌ Flash to XIAO only | ✅ Native executable + gdb/lldb on Mac |
| **Integration** | Flash to XIAO | Flash to XIAO + SWD |

With Python drivers, tier 2 is **structurally impossible** — `digitalio.DigitalInOut(pin)` has no
host implementation. With C drivers behind a **Platform Abstraction Layer (PAL)**, the driver
logic (debounce state machine, ADC conversion math, buzzer frequency calculation) compiles and
runs natively on macOS. A test can set `gpio_state = false`, call `button_update()`, advance a
fake timer past `debounce_ms`, and assert the callback fired — all in lldb with breakpoints, no
board attached.

The PAL is a thin header each driver includes for all register/peripheral access:

```
components/<type>/driver/<type>.c   — portable driver logic, calls only PAL
components/<type>/driver/pal/
    nrf52840/pal.c                  — real nrfx / CMSIS-Core calls (target build)
    host/pal.c                      — fake state in variables (unit-test build)
```

Anveil's mock already diverts application-logic debugging to the host. The C + PAL pattern
extends the same principle **one layer down** to the drivers themselves: hardware is the last
resort, not the first.

---

## What running via the CircuitPython interpreter means for real-time

- **No Python ISRs.** CircuitPython cannot run a Python function in interrupt context. Hardware
  events are serviced in C in the core and surfaced to Python only when code next **polls**
  (cf. `keypad`, `countio`, `rotaryio`). A Python `on_push` callback is *not* interrupt-driven —
  it fires when the main loop calls `.update()`.
- **GC pauses.** Mark-sweep GC stops the world ~1–10 ms at non-deterministic moments → audible
  jitter for musical timing.
- **Interpretation overhead.** Bytecode is ~100–1000× slower than C; a Python poll loop costs
  µs–ms per iteration with no deadline guarantee.
- **Cooperative scheduling.** `asyncio` is single-threaded, no preemption/priorities.
- **CircuitPython's own RT answer matches this architecture:** hard-RT work lives in C in the
  core (`audiocore`/`audiopwmio`/`synthio`, `keypad`), exposed via a buffered/polled API to Python.
  Python *orchestrates* (soft real-time); it never sits in the deterministic path.

---

## Decision

1. **Drivers → C with a PAL.** Implement `components/<type>/driver/<type>.c` in portable C;
   all hardware register/peripheral access goes through a `pal.h` interface. Provide two PAL
   implementations per component: `pal/nrf52840/pal.c` (nrfx/CMSIS, target build) and
   `pal/host/pal.c` (fake state in variables, native unit-test build).
2. **Bindings → CircuitPython native C modules** under `components/<type>/binding/`, exposing the
   existing semantic API (`On()/Off()/Start()/Measure()/on_push()/percent`, etc.).
3. **Keep the CircuitPython interpreter on the device.** The user app stays Python and
   host-independent; the mock is unchanged; the "one app runs on both" invariant is preserved.
4. **Real-time rule (binding contract):** *Hard real-time logic lives in C components; the Python
   app does soft-real-time orchestration only.* Latency-critical sequences (e.g. tap → debounce →
   tone/MIDI) are implemented inside the C component itself — the interpreter is never in the
   critical path.

---

## Consequences

**Survives the pivot (NOT dumped):**

- `product.yaml` schema and the BSG generator *pipeline* (parse → tree-shake → emit). It now
  emits C + binding files and gains a compile stage instead of copying `.py` files.
- `peripheral.py` semantic interface + `Board` registry — these *become the contract spec* the
  C bindings must satisfy.
- The Flutter/FastAPI mock (host Python, semantic layer) — untouched.
- `app/code.py` — untouched (interpreter stays).
- The 11 Python driver bodies — repurposed as the semantic reference + measurable baseline;
  only their internals get reimplemented in C.

**The actual new cost — firmware build:**

CircuitPython **cannot load native (C) modules at runtime** (no dynamic native `.mpy`, unlike
MicroPython). C components must be **compiled into a custom CircuitPython firmware**: clone CP
source, register modules in `ports/nrf`, configure `mpconfigboard`, build with
`arm-none-eabi-gcc`, emit a `.uf2`.

BSG therefore gains a real **firmware-build stage**, and `build/deploy.sh` changes from
"rsync `.py`" to "flash a generated `.uf2`." New toolchain dependencies: ARM GCC, CP source tree,
board port config. DoH is then available at the C-driver layer via SWD/J-Link + gdb on the XIAO
debug pads.

**Repo restructure implied (implementation session):**

```
components/<type>/
    driver/
        <type>.c          — portable driver logic (calls only pal.h)
        <type>.h
        pal/
            nrf52840/pal.c  — real nrfx/CMSIS calls (target build)
            host/pal.c      — fake state in variables (unit-test build, gdb/lldb on Mac)
    binding/
        <type>_binding.c  — CircuitPython native module glue
```

A `firmware/` build harness + pinned CircuitPython submodule under `bsg-bsp-gen/`.

---

## Deferred / explicitly not decided

- **Pure-C / RTOS escape hatch** (Zephyr or bare-metal nrfx, app in C) — reserved for a future
  product class that needs hard-RT *in application logic*. It breaks host-independence, so it is a
  deliberate per-product opt-out, not the default.
- **Latency measurement spike** — recommended as the *first implementation step* before investing
  in the full firmware-build system: build one C native-module component (tap/buzzer engine) on
  the XIAO, measure tap→tone latency + jitter vs the current Python driver. Concern #3 is
  currently intuition; the spike converts it to data cheaply.

---

## Recommended next action

Start with one **C driver + host PAL + unit-test harness** (e.g. `button`) — proves the PAL
pattern, confirms the driver is testable on Mac in gdb/lldb, and gives you a template for every
subsequent driver. This is unconditionally useful and de-risks the architecture before touching
the CircuitPython firmware-build system.

Then do the **latency measurement spike** (one C native module on the XIAO, real tap→tone latency
+ jitter numbers vs the Python baseline) — converts concern #3 from intuition to data and
validates the custom-firmware toolchain in one step.
