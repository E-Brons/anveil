"""CDG assets — symbol file copy and render script installation.

copy_symbols() populates <out_dir>/components/ so the output directory is
self-contained: circuit-diagram-cli resolves symbols from that local path
and needs no internet access or source tree reference at render time.
"""

import pathlib
import shutil

from constants_mvp import BOARD_TYPE

_SOURCE_DIR       = pathlib.Path(__file__).parent
_CDG_ROOT         = _SOURCE_DIR.parent
_COMMON_COMPS_DIR = _CDG_ROOT.parent / "git-submodule" / "circuit-diagram-components" / "common"

# Hard-coded: use zigzag us_resistor symbol (not the simple rectangle resistor).
# Source: git-submodule/circuit-diagram-components/common/us_resistor/us_resistor.xml
# The renderer (v4.0.2-pre) fails to parse negative values in <path data="...">.
# We emit a line-based equivalent that preserves the same GUID, terminals, and
# properties as us_resistor so the document schema is identical.
_US_RESISTOR_XML  = _COMMON_COMPS_DIR / "us_resistor" / "us_resistor.xml"

# us_resistor rendered with <line> segments instead of <path> — same GUID, same
# terminals (a/b), same properties (Resistance, DisplayResistance).
# Zigzag body: leads to _Middle±24, then 7 diagonal segments ±5 off-axis.
_US_RESISTOR_LINE_XML = """\
<?xml version="1.0" encoding="utf-8"?>
<component version="1.2" xmlns="http://schemas.circuit-diagram.org/circuitDiagramDocument/2012/component/xml">
  <declaration>
    <meta name="name" value="US Resistor" />
    <meta name="guid" value="7d06ac97-1dd4-43a3-b412-7dbc72b3c4e1" />
    <meta name="minsize" value="70" />
    <property name="Resistance" type="double" default="4700" serialize="resistance" display="Resistance">
      <formatting>
        <format conditions="$Resistance[lt]1000" value="$Resistance  \\u2126" />
        <format conditions="$Resistance[lt]1000000" value="$Resistance(div_1000)(round_1)  k\\u2126" />
        <format value="$Resistance(div_1000000)(round_1)  M\\u2126" />
      </formatting>
    </property>
    <property name="DisplayResistance" type="bool" default="true" serialize="displayresistance" display="Display value" />
  </declaration>
  <connections>
    <group conditions="horizontal">
      <connection name="a" start="_Start" end="_Middle-34x" edge="Start" />
      <connection name="b" start="_Middle+34x" end="_End" edge="End" />
    </group>
    <group conditions="!horizontal">
      <connection name="a" start="_Start" end="_Middle-34y" edge="Start" />
      <connection name="b" start="_Middle+34y" end="_End" edge="End" />
    </group>
  </connections>
  <render>
    <group conditions="horizontal">
      <line start="_Start" end="_Middle-24x" />
      <line start="_Middle-24x" end="_Middle-20x-5y" />
      <line start="_Middle-20x-5y" end="_Middle-12x+5y" />
      <line start="_Middle-12x+5y" end="_Middle-4x-5y" />
      <line start="_Middle-4x-5y" end="_Middle+4x+5y" />
      <line start="_Middle+4x+5y" end="_Middle+12x-5y" />
      <line start="_Middle+12x-5y" end="_Middle+20x+5y" />
      <line start="_Middle+20x+5y" end="_Middle+24x" />
      <line start="_Middle+24x" end="_End" />
    </group>
    <group conditions="horizontal,$DisplayResistance">
      <text value="$Resistance" x="_Middle" y="_Start-17" align="CentreCentre" />
    </group>
    <group conditions="!horizontal">
      <line start="_Start" end="_Middle-24y" />
      <line start="_Middle-24y" end="_Middle-20y-5x" />
      <line start="_Middle-20y-5x" end="_Middle-12y+5x" />
      <line start="_Middle-12y+5x" end="_Middle-4y-5x" />
      <line start="_Middle-4y-5x" end="_Middle+4y+5x" />
      <line start="_Middle+4y+5x" end="_Middle+12y-5x" />
      <line start="_Middle+12y-5x" end="_Middle+20y+5x" />
      <line start="_Middle+20y+5x" end="_Middle+24y" />
      <line start="_Middle+24y" end="_End" />
    </group>
    <group conditions="!horizontal,$DisplayResistance">
      <text value="$Resistance" x="_Start-14" y="_Middle" align="CentreRight" />
    </group>
  </render>
</component>
"""

# Built-in circuit-diagram symbols required for every document.
# wire.xml provides the renderer for <w> elements (GUID 6353882b-...).
_BUILTIN_SYMBOLS = [
    _COMMON_COMPS_DIR / "wire" / "wire.xml",
]


def copy_symbols(components, out_dir):
    """Copy needed .xml symbol files into out_dir/components/."""
    comp_out = out_dir / "components"
    comp_out.mkdir(parents=True, exist_ok=True)

    for src in _BUILTIN_SYMBOLS:
        if src.exists():
            shutil.copy2(src, comp_out / src.name)
        else:
            print(f"Warning: built-in symbol not found at {src}")

    board_src = _CDG_ROOT / "boards" / BOARD_TYPE / "xiao.xml"
    if board_src.exists():
        shutil.copy2(board_src, comp_out / "xiao.xml")
    else:
        print(f"Warning: board symbol not found at {board_src}")

    for comp in components:
        ctype = comp["type"]
        if ctype == "resistor":
            # Hard-coded source: us_resistor from git-submodule.
            # Written as line-based equivalent to work around renderer path parser.
            (comp_out / "resistor.xml").write_text(_US_RESISTOR_LINE_XML, encoding="utf-8")
            continue
        src = _CDG_ROOT / "components" / ctype / f"{ctype}.xml"
        if src.exists():
            shutil.copy2(src, comp_out / f"{ctype}.xml")
        elif not comp.get("_synthetic"):
            print(f"Warning: symbol not found for type '{ctype}' at {src}")


def write_render_script(out_dir):
    """Copy render.sh from the source directory into out_dir."""
    src = _SOURCE_DIR / "render.sh"
    dst = out_dir / "render.sh"
    shutil.copy2(src, dst)
    dst.chmod(0o755)
