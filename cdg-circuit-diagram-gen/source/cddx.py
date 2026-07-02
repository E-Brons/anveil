"""CDG CDDX emitter — OPC ZIP (.cddx) document builder.

A .cddx file is an Open Packaging Conventions ZIP with four required parts:
  [Content_Types].xml
  _rels/.rels
  docProps/core.xml
  circuitdiagram/Document.xml

Connectivity is encoded by shared cn-id: two <cn> elements with the same
integer id are electrically connected. Wires (<w>) are cosmetic only — they
carry no connectivity but make the diagram readable by drawing lines between
component terminals and board pads.
"""

import io
import zipfile
import xml.etree.ElementTree as ET

from constants_mvp import (
    BOARD_GUID, BOARD_SZ, BOARD_TYPE, BOARD_X, BOARD_Y,
    CANVAS_H, CANVAS_W, TYPE_GUID, TYPE_SZ, WIRE_COLOR, _type_guid,
)

# ---------------------------------------------------------------------------
# OPC boilerplate
# ---------------------------------------------------------------------------

_CONTENT_TYPES = """\
<?xml version="1.0" encoding="utf-8"?>
<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">
  <Default Extension="rels" ContentType="application/vnd.openxmlformats-package.relationships+xml" />
  <Default Extension="xml"  ContentType="application/vnd.circuitdiagram.document.main+xml" />
  <Override PartName="/docProps/core.xml"
            ContentType="application/vnd.circuitdiagram.document.core-properties+xml" />
</Types>"""

_RELS = """\
<?xml version="1.0" encoding="utf-8"?>
<Relationships xmlns="http://schemas.openxmlformats.org/package/2006/relationships">
  <Relationship Type="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/relationships/circuitDiagramDocument"
                Target="/circuitdiagram/Document.xml" Id="R1" />
  <Relationship Type="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/relationships/metadata/core-properties"
                Target="/docProps/core.xml" Id="R2" />
</Relationships>"""


def _core_xml(product_name: str) -> str:
    return f"""\
<?xml version="1.0" encoding="utf-8"?>
<coreProperties xmlns:dc="http://purl.org/dc/terms/"
                xmlns="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/metadata/core-properties">
  <dc:creator>Anveil CDG</dc:creator>
  <dc:title>{product_name}</dc:title>
</coreProperties>"""


# ---------------------------------------------------------------------------
# Circuit document
# ---------------------------------------------------------------------------

DOC_NS = "http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/document"
EC_NS  = "http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/document/component-descriptions"

ET.register_namespace("",   DOC_NS)
ET.register_namespace("ec", EC_NS)


def _build_document_xml(product, components, placements, comp_cns, board_cns, wire_segments):
    circuit = ET.Element(f"{{{DOC_NS}}}circuit", {"version": "1.4"})

    props = ET.SubElement(circuit, f"{{{DOC_NS}}}properties")
    ET.SubElement(props, f"{{{DOC_NS}}}width").text  = str(CANVAS_W)
    ET.SubElement(props, f"{{{DOC_NS}}}height").text = str(CANVAS_H)

    used_types = list(dict.fromkeys(c["type"] for c in components))
    type_to_def_id = {}

    defs = ET.SubElement(circuit, f"{{{DOC_NS}}}definitions")
    src  = ET.SubElement(defs, f"{{{DOC_NS}}}src")

    def_id = 0
    type_to_def_id[BOARD_TYPE] = def_id
    ET.SubElement(src, f"{{{DOC_NS}}}add", {
        "id":               str(def_id),
        "item":             BOARD_TYPE,
        f"{{{EC_NS}}}guid": BOARD_GUID,
    })
    def_id += 1
    for tname in used_types:
        type_to_def_id[tname] = def_id
        ET.SubElement(src, f"{{{DOC_NS}}}add", {
            "id":               str(def_id),
            "item":             tname,
            f"{{{EC_NS}}}guid": TYPE_GUID.get(tname, _type_guid(tname)),
        })
        def_id += 1

    elements = ET.SubElement(circuit, f"{{{DOC_NS}}}elements")

    # Board instance (id = 0)
    board_inst = ET.SubElement(elements, f"{{{DOC_NS}}}c", {
        "id":  "0",
        "tp":  f"{{{type_to_def_id[BOARD_TYPE]}}}",
        "x":   str(BOARD_X),
        "y":   str(BOARD_Y),
        "o":   "h",
        "sz":  str(BOARD_SZ),
        "flp": "false",
    })
    ET.SubElement(board_inst, f"{{{DOC_NS}}}prs")
    board_cns_el = ET.SubElement(board_inst, f"{{{DOC_NS}}}cns")
    for cn_id, pad_name in board_cns:
        ET.SubElement(board_cns_el, f"{{{DOC_NS}}}cn", {
            "id": str(cn_id),
            "pt": pad_name,
        })

    # Component instances (ids start at 1)
    for inst_id, comp in enumerate(components, start=1):
        cname = comp["name"]
        ctype = comp["type"]
        dnp   = comp.get("dnp", False)
        cx, cy = placements.get(cname, (50, 50))

        orientation = comp.get("_orientation", "h")
        c_el = ET.SubElement(elements, f"{{{DOC_NS}}}c", {
            "id":  str(inst_id),
            "tp":  f"{{{type_to_def_id.get(ctype, 0)}}}",
            "x":   str(cx),
            "y":   str(cy),
            "o":   orientation,
            "sz":  str(TYPE_SZ.get(ctype, 60)),
            "flp": "true" if ctype == "button" else "false",
        })
        prs = ET.SubElement(c_el, f"{{{DOC_NS}}}prs")
        if dnp:
            ET.SubElement(prs, f"{{{DOC_NS}}}p", {"k": "dnp", "v": "true"})
        if ctype == "resistor":
            resistance = str(int(comp.get("value", 4700)))
            ET.SubElement(prs, f"{{{DOC_NS}}}p", {"k": "resistance",        "v": resistance})
            ET.SubElement(prs, f"{{{DOC_NS}}}p", {"k": "displayresistance", "v": "true"})
            ref = comp.get("_ref", "")
            if ref:
                ET.SubElement(prs, f"{{{DOC_NS}}}p", {"k": "name", "v": ref})
        cns_el = ET.SubElement(c_el, f"{{{DOC_NS}}}cns")
        for cn_id, terminal in comp_cns.get(cname, []):
            ET.SubElement(cns_el, f"{{{DOC_NS}}}cn", {
                "id": str(cn_id),
                "pt": terminal,
            })

    # Wire segments — visual routing between component pins and board pads.
    # Wires carry no cn-id connectivity (see 555 reference: <w> has no <cns>).
    # Connectivity is encoded by shared cn-ids on <c> elements.
    # Without wires the diagram is electrically correct but visually unreadable.
    # Each segment is (x1, y1, x2, y2, wire_type) — wire_type drives the color.
    for seg in wire_segments:
        x1, y1, x2, y2 = seg[0], seg[1], seg[2], seg[3]
        wtype = seg[4] if len(seg) > 4 else "signal_digital"
        rgba  = WIRE_COLOR.get(wtype, WIRE_COLOR["signal_digital"])
        r, g, b, a = rgba

        if y1 == y2:  # horizontal
            w_el = ET.SubElement(elements, f"{{{DOC_NS}}}w", {
                "x": str(min(x1, x2)), "y": str(y1),
                "o": "h", "sz": str(abs(x2 - x1)), "flp": "false",
            })
        elif x1 == x2:  # vertical
            w_el = ET.SubElement(elements, f"{{{DOC_NS}}}w", {
                "x": str(x1), "y": str(min(y1, y2)),
                "o": "v", "sz": str(abs(y2 - y1)), "flp": "false",
            })
        else:
            continue  # skip degenerate segments

        fx = ET.SubElement(w_el, f"{{{DOC_NS}}}fx")
        ET.SubElement(fx, f"{{{DOC_NS}}}color", {
            "r": str(r), "g": str(g), "b": str(b), "a": str(a),
        })

    try:
        ET.indent(circuit, space="  ")
    except AttributeError:
        pass  # Python < 3.9

    buf = io.BytesIO()
    ET.ElementTree(circuit).write(buf, encoding="utf-8", xml_declaration=True)
    return buf.getvalue().decode("utf-8")


# ---------------------------------------------------------------------------
# ZIP emitter
# ---------------------------------------------------------------------------

def emit_cddx_zip(out_path, product, components, placements, comp_cns, board_cns, wire_segments, debug=False):
    """Write a valid OPC ZIP .cddx to out_path.

    If debug=True, also write the unzipped XML parts to <out_path.parent>/debug/
    for side-by-side comparison with reference files.
    """
    doc_xml = _build_document_xml(product, components, placements, comp_cns, board_cns, wire_segments)

    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as zf:
        zf.writestr("[Content_Types].xml",         _CONTENT_TYPES)
        zf.writestr("_rels/.rels",                 _RELS)
        zf.writestr("docProps/core.xml",           _core_xml(product.get("name", "")))
        zf.writestr("circuitdiagram/Document.xml", doc_xml)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_bytes(buf.getvalue())

    if debug:
        import pathlib
        debug_dir = out_path.parent / "debug"
        debug_dir.mkdir(exist_ok=True)
        (debug_dir / "[Content_Types].xml").write_text(_CONTENT_TYPES, encoding="utf-8")
        (debug_dir / "_rels.rels").write_text(_RELS, encoding="utf-8")
        (debug_dir / "core.xml").write_text(_core_xml(product.get("name", "")), encoding="utf-8")
        (debug_dir / "Document.xml").write_text(doc_xml, encoding="utf-8")
        print(f"Debug XML written to {debug_dir}/")
