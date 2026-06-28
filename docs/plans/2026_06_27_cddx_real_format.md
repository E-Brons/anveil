# CDDX Real Format Reference
**Date:** 2026-06-27 | **Source:** reverse-engineered from `docs/ref/circuit-diagram/` source + `~/Downloads/Trick\ and\ Treat\ Circuit\ Diagram.cddx` + `CircuitDiagram.Document.Test/Data/TestCircuit.cddx`

## Why this document exists

The brief at `docs/plans/2026_06_23_cdg_agent_brief.md` specified a **fabricated "self-consistent XML structure"** as the CDDX fallback. That format is entirely fictional and is rejected by `circuit-diagram-cli`. This document records the real format so future agents generate files that actually open.

---

## Component description files — `.xml`

The CLI's `component` subcommand accepts **`.xml`** only (not `.cddx`).

**Namespace:** `http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/component/xml`

**Canonical minimal template** (verbatim from `CircuitDiagram.Compiler.Test/Resources/TestComponent.xml`):

```xml
<?xml version="1.0" encoding="utf-8"?>
<component version="1.2" xmlns="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/component/xml">
  <declaration>
    <meta name="name"   value="Wire" />
    <meta name="author" value="Circuit Diagram" />
    <meta name="guid"   value="6353882b-5208-4f88-a83b-2271cc82b94f" />
  </declaration>
  <connections>
    <group>
      <connection start="_Start" end="_End" edge="both" />
    </group>
  </connections>
  <render>
    <group>
      <line start="_Start" end="_End" />
    </group>
  </render>
</component>
```

### `<declaration>` — `<meta>` keys

| `name` | Meaning |
|--------|---------|
| `name` | Display name (**required**) |
| `guid` | Stable UUID — the circuit document matches by this |
| `version` | SemVer string (e.g. `1.0.0`) — optional |
| `author` | Author string |

### `<connections>` — how pins are declared

```xml
<connections>
  <group>
    <!-- 2-terminal: start and end anchors -->
    <connection name="pin_a" start="_Start" end="_Start" edge="start" />
    <connection name="pin_b" start="_End"   end="_End"   edge="end" />

    <!-- named pin at an offset from start -->
    <connection name="cs"   start="_Start+20x" end="_Start+20x" edge="none" />
  </group>
</connections>
```

- `name` becomes the `pt` value in the circuit document's `<cn pt="...">` — this is what nets reference.
- `edge` ∈ `start | end | both | none`
- For **unnamed connections** (auto-assigned `#0`, `#1`, …) omit `name`.

### Coordinate syntax (component points)

All geometry is **anchor-relative**, never absolute pixels. Every point begins with one of:
- `_Start` — the component's start endpoint (left / top depending on orientation)
- `_Middle` — midpoint of the component
- `_End` — the component's end endpoint

Optional offsets follow the anchor:
- **Two-attribute form** (`start=` and `end=` as separate `x`/`y` attributes): `_Start+10` means ±10 on that axis
- **One-attribute form** (combined): `_Start+5x+10y` means +5 in x, +10 in y

Examples verified from `ComponentPointParserTest.cs`:
```
_Start              → anchor only
_Start+10           → offset on the implied axis (when used in x= or y= attribute)
_End-5              → negative offset
_Middle+15x-3y      → combined x/y offset in a single attribute
```

### `<render>` — drawing primitives

| Element | Key attributes |
|---------|----------------|
| `<line>` | `start`, `end` — component points |
| `<rect>` | `x`/`y` (points) OR `location`, `width`, `height`; optional `fill` |
| `<ellipse>` | `x`/`y` or `centre`, `rx`/`ry` |
| `<path>` | `start` (point), `data` (SVG-like path string) |
| `<text>` | `x`/`y` (points), `align` (e.g. `CentreCentre`, `TopLeft`), `value` or child `<value>` |

---

## Circuit document — `.cddx` OPC ZIP package

A `.cddx` is an **OPC ZIP archive** (same container as `.docx`). It must contain exactly these parts:

```
[Content_Types].xml
_rels/.rels
docProps/core.xml
docProps/extended.xml
circuitdiagram/Document.xml
```

### `[Content_Types].xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="xml"  ContentType="application/vnd.circuitdiagram.document.main+xml" />
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />
  <Override PartName="/docProps/core.xml"
            ContentType="application/vnd.circuitdiagram.document.core-properties+xml" />
  <Override PartName="/docProps/extended.xml"
            ContentType="application/vnd.circuitdiagram.document.extended-properties+xml" />
</Types>
```

### `_rels/.rels`

```xml
<?xml version="1.0" encoding="utf-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Type="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/relationships/circuitDiagramDocument"
                Target="/circuitdiagram/Document.xml" Id="R1" />
  <Relationship Type="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/relationships/metadata/core-properties"
                Target="/docProps/core.xml" Id="R2" />
  <Relationship Type="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/relationships/metadata/extended-properties"
                Target="/docProps/extended.xml" Id="R3" />
</Relationships>
```
`Id` values must be unique strings within the file; the values themselves are arbitrary.

### `docProps/core.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<coreProperties xmlns:dc="http://purl.org/dc/terms/"
                xmlns="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/metadata/core-properties">
  <dc:creator>Anveil</dc:creator>
  <dc:date>2026-06-27 00:00:00Z</dc:date>
</coreProperties>
```

### `docProps/extended.xml`

```xml
<?xml version="1.0" encoding="utf-8"?>
<extendedProperties xmlns="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/metadata/extended-properties">
  <application>Anveil CDG</application>
  <appVersion>1.0.0</appVersion>
</extendedProperties>
```

### `circuitdiagram/Document.xml`

Verified-renderable structure (from `TestCircuit.cddx` — use `version="1.0"`, not `"1.3"` which the writer source incorrectly emits):

```xml
<?xml version="1.0" encoding="utf-8"?>
<circuit version="1.0"
         xmlns:ec="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/document/component-descriptions"
         xmlns="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/document">
  <properties>
    <width>1600</width>
    <height>1000</height>
  </properties>
  <definitions>
    <src>
      <!-- source-less <src> = custom/local components, matched by ec:guid -->
      <add id="0" item="button"     ec:guid="<your-stable-guid-for-button>" />
      <add id="1" item="simple_led" ec:guid="<your-stable-guid-for-simple_led>" />
      <!-- ... one per unique component type used in <elements> ... -->
    </src>
  </definitions>
  <elements>
    <!-- Wire (visual only — does NOT participate in electrical connectivity) -->
    <w x="100" y="100" o="h" sz="80" />

    <!-- Component instance -->
    <c id="0" tp="{0}" x="100" y="100" o="h" sz="80" flp="false">
      <prs />
      <cns>
        <!-- cn id is the NET identifier: same id on two pins = same net -->
        <cn id="0" pt="pin_a" />   <!-- pt matches connection name in the .xml symbol -->
      </cns>
    </c>

    <!-- Second component on the same net: uses cn id="0" again -->
    <c id="1" tp="{1}" x="300" y="100" o="h" sz="80" flp="false">
      <prs />
      <cns>
        <cn id="0" pt="anode" />   <!-- same id="0" → electrically connected to btn pin_a -->
        <cn id="1" pt="cathode" />
      </cns>
    </c>
  </elements>
</circuit>
```

---

## Key rules

### Connectivity is by shared `cn id`, not geometry

```
cn id="0" on component A's pin X   ──── same net ────   cn id="0" on component B's pin Y
```
The reader stores `Dictionary<string, IList<NamedConnection>>` keyed by `id`. First pin seeds the list; every subsequent pin with the same `id` is `ConnectTo()`'d to all others. Wires (`<w>`) carry no `id` and are NEVER part of a net — they are cosmetic only.

Source: `CircuitDiagram.Document/InternalReader/ReaderContext.cs:64-79`

### `tp="{N}"` references `<definitions>/<add id="N">`

The `{` `}` braces are literal. The reader strips them: `value.Replace("{","").Replace("}","")`, then looks up the type by `id`. Matching against a loaded component description happens via `ec:guid`.

### Component attributes

| Attr | Values | Notes |
|------|--------|-------|
| `o` | `h` / `v` | orientation (horizontal / vertical) |
| `sz` | integer | component length in layout units |
| `flp` | `false` / `true` / `s` / `p+s` | flip state |

### CLI invocation

```bash
# Compile + preview a component symbol:
circuit-diagram-cli component <dir-or-file.xml> -o /tmp/out.png

# Render a circuit document (--components is the dir containing your .xml symbol files):
circuit-diagram-cli circuit circuit-diagram.cddx \
  --components cdg-circuit-diagram-gen/ \
  -o /tmp/circuit.png
```
The `--components` dir is scanned recursively for `*.xml` and `*.cdcom` files. If omitted, defaults to the directory of the input `.cddx`.

---

## Source references (in `docs/ref/circuit-diagram/`)

| Topic | File |
|-------|------|
| Component namespace constant | `CircuitDiagram.TypeDescriptionIO/Xml/XmlLoader.cs:48` |
| Declaration/meta reader | `CircuitDiagram.TypeDescriptionIO/Xml/Readers/DeclarationSectionReader.cs` |
| Connections reader | `CircuitDiagram.TypeDescriptionIO/Xml/Readers/ConnectionsSectionReader.cs` |
| Render primitives | `CircuitDiagram.TypeDescriptionIO/Xml/Readers/RenderSectionReader.cs` |
| Component point grammar | `CircuitDiagram.TypeDescriptionIO/Xml/Parsers/ComponentPoints/ComponentPointParser.cs` |
| Net connectivity (ReaderContext) | `CircuitDiagram.Document/InternalReader/ReaderContext.cs:64-79` |
| Document elements reader | `CircuitDiagram.Document/InternalReader/ElementsReader.cs` |
| Definitions reader | `CircuitDiagram.Document/InternalReader/DefinitionsReader.cs` |
| OPC content types / rel types | `CircuitDiagram.Document/{ContentTypeNames,RelationshipTypes,Namespaces}.cs` |
| Only real component example | `CircuitDiagram.Compiler.Test/Resources/TestComponent.xml` |
| Only real circuit example | `CircuitDiagram.Document.Test/Data/TestCircuit.cddx` |
