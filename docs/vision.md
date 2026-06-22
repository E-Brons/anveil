# Anveil Product Vision
*Forging Elegance*

## Mission

Make every maker happy.
Allow easy, seamless, debuggable real-world prototyping using python

Enable anyone to take a product idea from a sketch on a napkin to a fully functional prototype — with a working host mock, a hardware stack recommendation, and a single Python application that runs on both.

---

## Overview

```mermaid
flowchart TD

    PD[<b>User</b><br>Product Design]:::input
    APP[<b>User</b><br>Python Application]:::input

    CD[CircuitDesign]:::asset
    CP[CircuitPython]:::asset
    UW[Flutter UI]:::asset

    MG[Mock UI]:::output
    CCDX([CCDX<br>CircuitDesign]):::output
    HW([Prototype Dev Board<br>Build Schematics]):::output
    BSP[BSP<br> Board Support Package]:::output

    YAML([YAML<br>Product Descriptor]):::interface
    PI[Python Interface]:::interface

    PD          --> YAML

    UW          --> |Widgets| MG
    YAML        ---> |Generated| MG

    CP          --> |Components<br>Interpreter| BSP
    YAML        ---> |Generated| BSP

    CD          --> |Components| CCDX
    YAML        ---> |Generated| CCDX --> |Generated| HW
    BSP         -.-o |SW Support for| HW

    BSP         --o |Implement| PI
    MG          --o |Implement| PI
    PI          <---> |Call| APP

    classDef input  fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef asset fill:#FFF3E0,stroke:#FB8C00,stroke-width:2px,color:#1E293B
    classDef output fill:#E0E7FF,stroke:#4338CA,stroke-width:2px,color:#312E81
    classDef interface fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
```

## User Story

The user brings the **Product Idea and Design** (Top-Bottom)
The toolset helps generating:
- Circuit Diagram
- Dev-Board Build Schematics
- BSP (Board support SW layer)
- Mock UI Application

Then the user programs their **Python Application** seamlessly interfacing either the actual board or the mock application.

---

## Product Design

```mermaid
flowchart TD

    PD[<b>User</b><br>Product Design]:::input
    YAML([YAML<br>Product Descriptor]):::interface
    PD          --> YAML

    classDef input  fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef interface fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
```

**Goal:** Produce a complete, machine-readable descriptor of the product's I/O and internal components.

### Upload photos

The user uploads one or more images of the intended product (sketch, reference photo, inspiration).

### Sketch I/O geometry

The user draws geometric shapes directly over the image to mark each physical I/O:
- Buttons, switches
- LEDs (single color, RGB)
- Displays
- Speakers, microphones
- Connectors (USB, audio jack, etc.)

### Add non-I/O instruments

Internal components with no direct physical presence are added manually:
- ADC channels
- RTC
- Flash / NVM
- IMU / sensors
- Communication buses (Bluetooth, WiFi, etc.)

### Select components from library

Each I/O and instrument is bound to a component from a curated, versioned library.

### Edit component properties *(Future enhancement)*

Components expose editable properties, modeled similarly to LabView nodes:
- Digital and/or analog inputs and outputs
- Basic serial connectivity (I2C, SPI, UART)
- Transfer functions for sensors (e.g. temperature → ADC value mapping)
- Conditional logic (e.g. assert GPIO before reading ADC for battery voltage measurement)

> Note: property editing covers a wide range of complexity. Simple sensor mappings (X → Y + ΔY)
> are tractable. More complex conditional hardware sequences are deferred as future enhancements.

### AI assistance *(Future enhancement)*

Any step in this phase may be assisted or automated by AI in later product phases —
e.g. auto-detecting I/O from an uploaded photo, or suggesting component bindings.

### Output

A complete, expandable, machine-readable YAML product descriptor capturing:
- Product appearance (3D)
- All Inputs, Outputs
    - Topology
    - Type
    - Component Binding
    - Configuration (when applicable)
    - Product Geometry Binding (when applicable)
    - Inc. internal (non visible) instruments

---

## Schematic Generation

```mermaid
flowchart TD

    CD[CircuitDesign]:::asset
    YAML([YAML<br>Product Descriptor]):::interface
    CCDX([CCDX<br>CircuitDesign]):::output
    HW([Prototype Dev Board<br>Build Schematics]):::output

    CD          --> |Components| CCDX
    YAML        --> |Generated| CCDX --> |Generated| HW

    classDef asset fill:#FFF3E0,stroke:#FB8C00,stroke-width:2px,color:#1E293B
    classDef output fill:#E0E7FF,stroke:#4338CA,stroke-width:2px,color:#312E81
    classDef interface fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
```

**Goal:** Translate the product descriptor into buildable hardware documentation.

This phase is AI-centered. Given the constrained input (a closed list of predefined components),
schematic generation is a tractable problem. All output must be thoroughly validated.

### Circuit diagram

A standard circuit schematic using the [circuit-diagram.org](https://www.circuit-diagram.org/) `.cddx` format —
provides component models, document structure, and a viewer.

### Dev board stack

A physical build guide for the prototype:
- Bill of Materials (BOM)
- Dev board + peripheral shield stacking layout
- Inter-floor connector map (wire color per connection, per floor)
- Basic soldering instructions where unavoidable

---

## Mock Generation

```mermaid
flowchart TD

    UW[Flutter UI]:::asset
    MG[Mock UI]:::output
    YAML([YAML<br>Product Descriptor]):::interface
    PI[Python Interface]:::interface

    UW          --> |Widgets| MG
    YAML        --> |Generated| MG
    MG          --o |Implement| PI

    classDef asset fill:#FFF3E0,stroke:#FB8C00,stroke-width:2px,color:#1E293B
    classDef output fill:#E0E7FF,stroke:#4338CA,stroke-width:2px,color:#312E81
    classDef interface fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
```

**Goal:** Generate a fully functional host-side mock of the hardware, driven by the product descriptor.

- Built with **Flutter/Dart** for full cross-platform support (macOS, Windows, Linux, browser)
- Communicates with the Python backend via **WebSocket** (FastAPI)
- Exposes a **Python interface** identical to the BSP interface
- Enables full application development and testing without any hardware

### Mock difficulty spectrum

Most components mock cleanly. Real-time fidelity is an honest, accepted trade-off:

| Easy to mock | Hard / out of scope |
|---|---|
| Buttons, LEDs, RGB | Audio streaming (mic / speaker) |
| Displays (I2C / SPI) | Precise PWM / servo timing |
| Flash / NVM | Real BLE connection stack |
| Slow ADC (temp, battery) | High-speed ADC / DSP |
| UART | Sub-millisecond ISR behavior |
| BLE advertising / scanning | USB audio class |

> The mock is not a hardware emulator — it is an **application logic development environment**.
> Real-time edge cases are validated on real hardware. This is not a limitation;
> CircuitPython on the device carries the same real-time constraints.

---

## BSP (Board Support Package)

```mermaid
flowchart TD

    CP[CircuitPython]:::asset
    HW([Prototype Dev Board<br>Build Schematics]):::output
    BSP[BSP<br> Board Support Package]:::output
    YAML([YAML<br>Product Descriptor]):::interface
    PI[Python Interface]:::interface

    CP          --> |Components<br>Interpreter| BSP
    YAML        ---> |Generated| BSP
    BSP         -.-o |SW Support for| HW
    BSP         --o |Implement| PI

    classDef asset fill:#FFF3E0,stroke:#FB8C00,stroke-width:2px,color:#1E293B
    classDef output fill:#E0E7FF,stroke:#4338CA,stroke-width:2px,color:#312E81
    classDef interface fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
```

**Goal:** Provide a hardware-side implementation of the same Python interface as the mock.

- Written in **C** for performance and direct hardware access
- Exposes the same Python interface consumed by the application (via CircuitPython bindings)
- Covers all components defined in the product descriptor

---

## Python Application

```mermaid
flowchart TD

    APP[<b>User</b><br>Python Application]:::input
    PI[Python Interface]:::interface
    HW([Prototype Dev Board<br>Build Schematics]):::output
    BSP[BSP<br> Board Support Package]:::output
    MG[Mock UI]:::output

    BSP         -.-o |SW Support for| HW
    BSP         --o |Implement| PI
    MG          --o |Implement| PI
    PI          <---> |Call| APP

    classDef input  fill:#DCFCE7,stroke:#16A34A,stroke-width:2px,color:#14532D
    classDef interface fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
    classDef output fill:#E0E7FF,stroke:#4338CA,stroke-width:2px,color:#312E81
```

**Goal:** A single Python application that runs unmodified on both the real device and the host mock.

- Written in **CircuitPython**-compatible Python
- Runs on the embedded device via the **python interface** implemented by **BSP**
- Runs on the host via the **python interface** implemented by **Mock Application**

---

## Design principles

- **Product-first**: the workflow starts from the user experience, not from a dev board
- **Honest abstractions**: the mock reflects what Python can actually do — no false promises on real-time
- **Predefined component library**: keeps schematic generation tractable and outputs trustworthy
- **Single source of truth**: the YAML descriptor drives all downstream phases
- **AI-augmented, not AI-dependent**: the workflow functions without AI; AI may accelerate it
