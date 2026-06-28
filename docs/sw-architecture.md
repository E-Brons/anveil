# Anveil — Software Architecture
## *Forging Elegance*

---

## Stack Overview

### PDT - Product Design Tool

```mermaid
flowchart LR

    USR((user))
    subgraph PDT[<b>Product Design Tool]
      style PDT      fill:#F2FAFF,stroke:#1E3A8A,stroke-width:2px,color:#0F172A
      FE[Frontend<br/><b><i>Flutter]:::flutter
      FE <-->|"WebSocket (FastAPI)"| BE[Backend<br/><b><i>Python]:::python
      ASSET([Asset Files]):::file
    end
    YAML([Product Descriptor<br/><b>YAML]):::file

    USR --> FE 
    BE --> YAML
    USR --> ASSET --> YAML

    classDef file     fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
    classDef flutter  fill:#54C5F8,stroke:#01579B,stroke-width:2px,color:#F1F5F9
    classDef python   fill:#FFD43B,stroke:#3776AB,stroke-width:3px,color:#3776AB
```

### CDG - Circuit Design Generator

```mermaid
flowchart LR

    USR((user))
    YAML([Product Descriptor<br/><b>YAML]):::file
    subgraph CDG[<b>Circuit Design Generator]
      style CDG     fill:#F2FAFF,stroke:#1E3A8A,stroke-width:2px,color:#0F172A
      GEN[Circuit Design Generator<br/><b><i>Python]:::python
      GEN --o WIG[Components Library]:::cddx
    end
    CD["Circuit Diagram<br/><i><b>CDDX"]:::cddx

    YAML --> CDG --> CD -.-> |Prepare Production Files| USR

    classDef file     fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
    classDef python   fill:#FFD43B,stroke:#3776AB,stroke-width:3px,color:#3776AB
    classDef cddx     fill:#FFFFCC,stroke:#01579B,stroke-width:2px,color:#01579B

```

### DIG - DIY Instructions Generator

```mermaid
flowchart LR

    USR((user))
    YAML([Product Descriptor<br/><b>YAML]):::file
    subgraph DIG[<b>DIY Instructions Generator]
      style DIG     fill:#F2FAFF,stroke:#1E3A8A,stroke-width:2px,color:#0F172A
      GEN[DIY Instructions Generator<br/><b><i>Python]:::python
      GEN --o WIG[Components Library]:::file
    end
    GUIDE["Prototype Dev-Board<br/>DIY Build Guide<br/><i><b>HTML + SVG"]:::html

    YAML --> DIG --> GUIDE -.-> |Assemble Prototype| USR

    classDef file     fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
    classDef python   fill:#FFD43B,stroke:#3776AB,stroke-width:3px,color:#3776AB
    classDef cddx     fill:#FFFFCC,stroke:#01579B,stroke-width:2px,color:#01579B
    classDef html     fill:#FFF3E0,stroke:#E65100,stroke-width:2px,color:#BF360C

```

### MAG - Mock Application Generator

```mermaid
flowchart LR

    USR((User's<br/>Application<br><b><i>python)):::python
    YAML([Product Descriptor<br/><b>YAML]):::file
    subgraph MAG[<b>Mock Application Generator]
      style MAG     fill:#F2FAFF,stroke:#1E3A8A,stroke-width:2px,color:#0F172A
      GEN[Mock Application Generator<br/><b><i>Python]:::python
      GEN --o WIG[Components Library]:::flutter
    end
    subgraph APP[<b>Host Mock App]
      style APP      fill:#F2FAFF,stroke:#1E3A8A,stroke-width:2px,color:#0F172A
      FE[Frontend<br/><b><i>Flutter]:::flutter
      FE <-->|"WebSocket (FastAPI)"| BE[Backend<br/><b><i>Python]:::python
    end

    YAML --> MAG --> APP <-.-> |Python Interface| USR

    classDef file      fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
    classDef flutter   fill:#54C5F8,stroke:#01579B,stroke-width:2px,color:#F1F5F9
    classDef python    fill:#FFD43B,stroke:#3776AB,stroke-width:3px,color:#3776AB

```
### BSG - Board Support Package Generator

```mermaid
flowchart LR

    USR((User's<br/>Application<br><b><i>python)):::python
    YAML([Product Descriptor<br/><b>YAML]):::file
    subgraph BSG[<b>Board Support Generator]
      style BSG     fill:#F2FAFF,stroke:#1E3A8A,stroke-width:2px,color:#0F172A
      GEN[Mock Application Generator<br/><b><i>Python]:::python
      GEN --o CP[Components Library<br/><i><b>CircuitPython]:::cp
      CP --o C[C Drivers<br/><i><b>C]:::c
      CP --o P[Python Binding<br/><i><b>python]:::python
      end
    BSP[Board Support Generator<br><b>CircuitPython]:::cp

    YAML --> BSG --> BSP <-.-> |Python Interface| USR

    classDef file     fill:#F1F5F9,stroke:#475569,stroke-width:2px,color:#1E293B
    classDef python   fill:#FFD43B,stroke:#3776AB,stroke-width:3px,color:#3776AB
    classDef cddx     fill:#FFFFCC,stroke:#01579B,stroke-width:2px,color:#01579B
    classDef cp       fill:#31E799,stroke:#007700,stroke-width:3px,color:#007700
    classDef c        fill:#00BFBF,stroke:#006060,stroke-width:3px,color:#156565
```

---

## Technology Decisions

| Layer | Technology | Rationale |
|---|---|---|
| **User Application** | CircuitPython-compatible Python | Same code runs on host and device |
| **Product Descriptor** | YAML | Human-readable and editable |
| **PDT** - Design Tool UI | Flutter / Dart | Cross-platform, custom rendering, modern look |
| **CDG** - Embedded interpreter | CircuitPython | Python on nRF52840, UF2 bootloader deploy |
| **CDG** - Circuit schematic | CDDX (circuit-diagram.org) | Open format, component library, viewer available |
| **DIG** - DIY Guide | HTML + inline SVG (stdlib) | Visual step-by-step build guide; vector diagrams; opens in any browser; print-to-PDF capable |
| **MAG** - Mock UI | Flutter / Dart | Same framework as design tool |
| **MAG** - Mock ↔ Python bridge | WebSocket (FastAPI) | Bidirectional, real-time hardware event simulation |
| **MAG** - Python host runtime | FastAPI + asyncio | Async-native, WebSocket built-in, lightweight |
| **BSG** - BSP implementation | C | Direct hardware access, performance, ISR support |
| **BSG** - BSP Python bindings | CircuitPython native C modules | Exposes C drivers as Python objects |

---

## Project Tree (Layout)

```
anveil/
├── pdt-product-design-tool/  # Inter-platfrom user-input application
│   ├── frontend/             # Flutter
│   ├── agents/               # Agents scripts, skills, etc.
│   └── backend/              # Python
├── cdg-circuit-diagram-gen/  # Code to generate the Circuit Diagram
│   ├── source/               # Python source to generate Circuit Diagram from yaml-descriptor and components
│   ├── boards/               # Boards Library
│   └── components/           # Components Library
│     └── gizmo/              # any gizmo (e.g. button, led, sensor)
├── dig-diy-instructions-gen/ # Code to generate the visual DIY Build Guide
│   ├── source/               # Python source: product.yaml -> HTML+SVG assembly guide
│   └── components/           # Per-component assembly notes / SVG glyphs
│     └── gizmo/              # any gizmo (e.g. button, led, sensor)
├── mag-mock-app-gen/         # Code to generate the mock app
│   ├── source/               # Python source to generate a mock application from yaml-descriptor and components
│   └── components/           # Components Library
│     └── gizmo/              # any gizmo (e.g. button, led, sensor)
│       ├── backend/          # Python source for the specific component
│       └── frontend/         # Flutter source for the specific component
├── bsg-bsp-gen/              # BSP Generator - Hardware drivers + CircuitPython bindings
│   ├── source/               # Python source to generate a BSP from yaml-descriptor and components
│   └── components/           # Components Library
│     └── gizmo/              # any gizmo (e.g. button, led, sensor)
│       ├── driver/           # C Driver source for the specific component
│       └── binding/          # Python source for binding the specific component
├── docs/
│   ├── plans/
│   │   └─ <yyyy_mm_dd_name>  # one folder per feature plan
│   ├── vision.md
│   └── sw-architecture.md
├── examples/
│   └── <yyyy_mm_dd_name>/    # one folder per example (used for development)
└── assets/
    └── brand.png
```

### Generated User Application
```
~/.../                        # external folder in user space
└── user-app/                 # user's project name
    ├── .git/                 # Any application comes revision-tracking ready
    ├── build/                # Scripts to build and deploy both host app and HW target
    ├── include/              # Python Interface definition
    ├── assets/
    │   ├── user/             # User input files (images, text, other)
    │   │   ├── images/       # User uploaded (or generated) images to PDT
    │   │   ├── assistent/    # Agents conversation history (JSONs) during PDT
    │   │   └── other/        # Other user input files uploaded to PDT
    │   ├── schema/           # YAML product descriptor schema
    │   ├── maker-guide/      # Product's Maker Guide
    │   └── circuit-diagram/  # Product's Circuit Diagram
    ├── bsp/                  # CircuitPython Board Support Package - C and Python Binding
    ├── mock/                 # Flutter Application with python backend - mocking the actual product
    │   ├── backend/          # Python source for the mock app BE
    │   └── frontend/         # Flutter source for the mock app FE
    ├── app/                  # ** user code ** - Python application
    └── ...                   # ** user content **

```

---