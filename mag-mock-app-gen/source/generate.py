#!/usr/bin/env python3
"""MAG — Mock Application Generator.

Usage:
    python source/generate.py --yaml <path/to/product.yaml> --out <output_dir>

Reads product.yaml, filters non-DNP components with mock support, and emits:
    <out>/assets/user/leds/<name>_on.png   (glow overlay per LED)
    <out>/mock/backend/_send.py
    <out>/mock/backend/board_server.py
    <out>/mock/backend/board.py
    <out>/mock/backend/components/<type>.py
    <out>/mock/frontend/assets/product.png
    <out>/mock/frontend/assets/leds/<name>_on.png
    <out>/mock/frontend/pubspec.yaml
    <out>/mock/frontend/lib/main.dart
    <out>/mock/frontend/lib/board_layout.dart
    <out>/mock/frontend/lib/components/<type>.dart
    <out>/build/run_mock.sh
"""

import argparse
import math
import os
import shutil
import stat
import textwrap

import yaml

# ── constants ────────────────────────────────────────────────────────────────

TYPE_CLASS = {
    "button":        ("Button",       "button"),
    "simple_led":    ("SimpleLED",    "simple_led"),
    "passive_piezo": ("PassivePiezo", "passive_piezo"),
    "gp_output":     ("GpOutput",     "gp_output"),
    "adc_in":        ("ADCIn",        "adc_in"),
    "usb":           ("Usb",          "usb"),
}

HARD_SKIP = {"qspi_flash", "reset_button", "lipo_charger"}

TYPE_ALIAS = {
    "usb_cdc": "usb",
}

TYPE_KWARGS = {
    "simple_led": ("color",),
    "adc_in":     ("v_min", "v_max"),
}

DART_IMPORTS = {
    "adc_in":        "adc_in",
    "usb":           "usb",
}

DART_WIDGET = {
    "adc_in": "AdcInWidget",
    "usb":    "UsbWidget",
}

# Color name → RGBA tuple (full brightness, used for glow images)
COLOR_RGBA = {
    "red":    (255,  50,  50, 255),
    "green":  ( 50, 255,  80, 255),
    "blue":   ( 50, 150, 255, 255),
    "yellow": (255, 220,   0, 255),
    "purple": (180,  50, 255, 255),
    "white":  (255, 255, 255, 255),
    "amber":  (255, 170,   0, 255),
}

PRODUCT_IMAGE_NAME = "product.png"

# ── helpers ───────────────────────────────────────────────────────────────────

def _mkdir(path):
    os.makedirs(path, exist_ok=True)


def _write(path, content):
    _mkdir(os.path.dirname(path))
    with open(path, "w", encoding="utf-8") as fh:
        fh.write(content)


def _copy(src, dst):
    _mkdir(os.path.dirname(dst))
    shutil.copy2(src, dst)


# ── YAML parsing ─────────────────────────────────────────────────────────────

def _load_components(yaml_path):
    with open(yaml_path, encoding="utf-8") as fh:
        doc = yaml.safe_load(fh)
    result = []
    for comp in doc.get("components", []):
        if comp.get("dnp"):
            continue
        raw_type = comp.get("type", "")
        resolved = TYPE_ALIAS.get(raw_type, raw_type)
        if resolved in HARD_SKIP or resolved not in TYPE_CLASS:
            continue
        comp = dict(comp)
        comp["_type"] = resolved
        result.append(comp)
    return result


def _load_image_size(yaml_path):
    """Return (width, height) of product.png from the assets dir next to the schema."""
    img_path = os.path.join(os.path.dirname(yaml_path), "..", "user", "images", PRODUCT_IMAGE_NAME)
    img_path = os.path.normpath(img_path)
    try:
        from PIL import Image
        with Image.open(img_path) as img:
            return img.size, img_path
    except Exception:
        return (980, 388), img_path  # fallback to known dimensions


# ── LED glow image generation ─────────────────────────────────────────────────

def _glow_dot(color_rgba, w_px, h_px):
    from PIL import Image, ImageDraw, ImageFilter
    # Work at 3× resolution then downscale for anti-aliased glow
    scale = 3
    W, H = w_px * scale, h_px * scale
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = W // 2, H // 2
    r = min(W, H) // 2
    cr, cg, cb, _ = color_rgba
    # Outer soft halo
    draw.ellipse([cx - r, cy - r, cx + r, cy + r], fill=(cr, cg, cb, 60))
    # Mid glow
    draw.ellipse([cx - r + r // 3, cy - r + r // 3,
                  cx + r - r // 3, cy + r - r // 3], fill=(cr, cg, cb, 160))
    # Bright core
    core = r // 3
    draw.ellipse([cx - core, cy - core, cx + core, cy + core], fill=(cr, cg, cb, 255))
    # White hot centre
    hot = max(2, core // 2)
    draw.ellipse([cx - hot, cy - hot, cx + hot, cy + hot], fill=(255, 255, 255, 200))
    blurred = img.filter(ImageFilter.GaussianBlur(radius=scale * 1.5))
    return blurred.resize((w_px, h_px), Image.LANCZOS)


def _glow_rect(color_rgba, w_px, h_px):
    from PIL import Image, ImageDraw, ImageFilter
    scale = 3
    W, H = w_px * scale, h_px * scale
    img = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cr, cg, cb, _ = color_rgba
    pad = max(2, scale * 2)
    draw.rectangle([pad, pad, W-pad, H-pad], fill=(cr, cg, cb, 60))
    draw.rectangle([pad*2, pad*2, W-pad*2, H-pad*2], fill=(cr, cg, cb, 160))
    draw.rectangle([pad*3, pad*3, W-pad*3, H-pad*3], fill=(cr, cg, cb, 255))
    cx, cy = W//2, H//2
    hot_w, hot_h = max(2, W//4), max(2, H//4)
    draw.rectangle([cx-hot_w, cy-hot_h, cx+hot_w, cy+hot_h], fill=(255,255,255,180))
    blurred = img.filter(ImageFilter.GaussianBlur(radius=scale * 1.2))
    return blurred.resize((w_px, h_px), Image.LANCZOS)


def _glow_ring(color_rgba, w_px, h_px):
    from PIL import Image, ImageDraw, ImageFilter
    img = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    cx, cy = w_px // 2, h_px // 2
    rx = w_px // 2 - 4
    ry = h_px // 2 - 4
    r, g, b, _ = color_rgba
    for thickness, alpha in [(6, 200), (10, 120), (14, 60), (18, 25)]:
        draw.ellipse([cx - rx, cy - ry, cx + rx, cy + ry],
                     fill=None, outline=(r, g, b, alpha), width=thickness)
    return img.filter(ImageFilter.GaussianBlur(radius=3))


def _glow_heartbeat(color_rgba, w_px, h_px):
    from PIL import Image, ImageDraw, ImageFilter
    img = Image.new("RGBA", (w_px, h_px), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    r, g, b, _ = color_rgba
    cx, cy = w_px // 2, h_px // 2
    # Normalised heartbeat waypoints (0–1 range)
    pts_norm = [
        (0.00, 0.5), (0.10, 0.5), (0.15, 0.5),
        (0.20, 0.2), (0.25, 0.8), (0.30, 0.1),
        (0.35, 0.9), (0.40, 0.5), (0.50, 0.5),
        (0.60, 0.5), (0.65, 0.3), (0.70, 0.7),
        (0.75, 0.5), (1.00, 0.5),
    ]
    pts = [(int(x * w_px), int(y * h_px)) for x, y in pts_norm]
    # Glow pass (thick, transparent)
    for thickness, alpha in [(8, 80), (5, 160), (3, 255)]:
        draw.line(pts, fill=(r, g, b, alpha), width=thickness, joint="curve")
    return img.filter(ImageFilter.GaussianBlur(radius=1))


def _gen_led_images(components, out_dir, img_w, img_h):
    """Generate glow PNGs for every LED component that has x_pct/y_pct."""
    from PIL import Image
    leds_src_dir = os.path.join(out_dir, "assets", "components", "leds")
    leds_fe_dir  = os.path.join(out_dir, "mock", "frontend", "assets", "leds")
    _mkdir(leds_src_dir)
    _mkdir(leds_fe_dir)

    for comp in components:
        if comp["_type"] != "simple_led":
            continue
        if "x_pct" not in comp:
            continue

        name  = comp["name"]
        color = comp.get("color", "white")
        shape = comp.get("glow_shape", "dot")
        rgba  = COLOR_RGBA.get(color, (255, 255, 255, 255))

        # pixel size of the glow image = percentage of the image canvas
        w_pct = comp.get("w_pct", 6.0)
        h_pct = comp.get("h_pct", 10.0)
        w_px  = max(20, int(img_w * w_pct / 100))
        h_px  = max(20, int(img_h * h_pct / 100))

        if shape == "ring":
            glow = _glow_ring(rgba, w_px, h_px)
        elif shape == "heartbeat":
            glow = _glow_heartbeat(rgba, w_px, h_px)
        elif shape == "rect":
            glow = _glow_rect(rgba, w_px, h_px)
        else:
            glow = _glow_dot(rgba, w_px, h_px)

        fname = f"{name}_on.png"
        glow.save(os.path.join(leds_src_dir, fname))
        glow.save(os.path.join(leds_fe_dir,  fname))
        print(f"  glow image: {name} ({shape}, {color}, {w_px}×{h_px}px)")


# ── template strings ─────────────────────────────────────────────────────────

_SEND_PY = textwrap.dedent("""\
    # Generated by MAG — replaced at startup by board_server
    def send(msg):
        pass
""")

_BOARD_SERVER_PY = textwrap.dedent("""\
    # Generated by MAG — Mock Application Generator
    import asyncio
    import json
    import os
    import sys
    import threading
    import importlib.util

    sys.path.insert(0, os.path.dirname(__file__))

    from fastapi import FastAPI, WebSocket, WebSocketDisconnect
    import uvicorn

    app = FastAPI()
    _clients = []
    _loop = None


    async def _ws_broadcast(msg):
        data = json.dumps(msg)
        for ws in list(_clients):
            try:
                await ws.send_text(data)
            except Exception:
                _clients.remove(ws)


    def _sync_send(msg):
        if _loop:
            asyncio.run_coroutine_threadsafe(_ws_broadcast(msg), _loop)


    @app.on_event("startup")
    async def _startup():
        global _loop
        _loop = asyncio.get_event_loop()
        import _send as sm
        sm.send = _sync_send
        t = threading.Thread(target=_run_user_code, daemon=True)
        t.start()


    def _run_user_code():
        app_path = os.path.join(os.path.dirname(__file__), "..", "..", "app", "code.py")
        app_path = os.path.normpath(app_path)
        spec = importlib.util.spec_from_file_location("code", app_path)
        mod = importlib.util.module_from_spec(spec)
        os.environ["ANVEIL_MOCK"] = "1"
        spec.loader.exec_module(mod)


    @app.websocket("/ws")
    async def _ws_endpoint(websocket: WebSocket):
        await websocket.accept()
        _clients.append(websocket)
        try:
            while True:
                raw = await websocket.receive_text()
                msg = json.loads(raw)
                if msg.get("type") == "input":
                    from board import Board
                    comp = Board.get(msg["component"])
                    if comp is not None and hasattr(comp, "handle_event"):
                        comp.handle_event(msg["event"], msg.get("payload"))
        except WebSocketDisconnect:
            if websocket in _clients:
                _clients.remove(websocket)


    if __name__ == "__main__":
        uvicorn.run("board_server:app", host="0.0.0.0", port=8000, reload=False)
""")

_RUN_MOCK_SH = textwrap.dedent("""\
    #!/bin/bash
    set -e
    cd "$(dirname "$0")/.."
    # Add macOS desktop support if the platform folder is absent (first run only)
    if [ ! -d mock/frontend/macos ]; then
        flutter create --platforms=macos mock/frontend
    fi
    ANVEIL_MOCK=1 uvicorn mock.backend.board_server:app --host 0.0.0.0 --port 8000 &
    BACKEND_PID=$!
    sleep 1
    cd mock/frontend && flutter run -d macos &
    FLUTTER_PID=$!
    trap "kill $BACKEND_PID $FLUTTER_PID 2>/dev/null" EXIT
    wait
""")


# ── board.py generator ────────────────────────────────────────────────────────

def _gen_board_py(components):
    used_types = sorted({c["_type"] for c in components})
    lines = ["# Generated by MAG — mock Board registry (semantic layer only, no pins)", ""]
    lines += [
        "class Board:",
        "    _registry = {}",
        "",
        "    @classmethod",
        "    def add(cls, component): cls._registry[component.name] = component",
        "",
        "    @classmethod",
        "    def get(cls, name): return cls._registry.get(name)",
        "",
        "",
        "board = Board()",
        "",
    ]
    for t in used_types:
        cls_name, mod_name = TYPE_CLASS[t]
        lines.append(f"from components.{mod_name} import {cls_name}")
    lines.append("")
    for comp in components:
        t = comp["_type"]
        cls_name, _ = TYPE_CLASS[t]
        name = comp["name"]
        extra = ""
        for kw in TYPE_KWARGS.get(t, ()):
            if kw in comp:
                v = comp[kw]
                extra += f', {kw}="{v}"' if isinstance(v, str) else f", {kw}={v}"
        lines.append(f'_{name} = {cls_name}(name="{name}"{extra})')
        lines.append(f"Board.add(_{name})")
    lines.append("")
    return "\n".join(lines)


# ── pubspec.yaml generator ────────────────────────────────────────────────────

def _gen_pubspec_yaml(led_names):
    asset_entries = ["    - assets/product.png"]
    if led_names:
        asset_entries.append("    - assets/leds/")
    asset_block = "\n".join(asset_entries)
    return (
        "name: mock_app\n"
        "description: Anveil mock — generated\n"
        "publish_to: none\n"
        "version: 1.0.0+1\n"
        "environment:\n"
        "  sdk: '>=3.0.0 <4.0.0'\n"
        "  flutter: \">=3.10.0\"\n"
        "dependencies:\n"
        "  flutter:\n"
        "    sdk: flutter\n"
        "  web_socket_channel: ^2.4.0\n"
        "dev_dependencies:\n"
        "  flutter_test:\n"
        "    sdk: flutter\n"
        "  flutter_lints: ^3.0.0\n"
        "flutter:\n"
        "  uses-material-design: true\n"
        "  assets:\n"
        f"{asset_block}\n"
    )


_MAIN_DART = textwrap.dedent("""\
    import 'package:flutter/material.dart';
    import 'package:web_socket_channel/web_socket_channel.dart';
    import 'board_layout.dart';

    void main() => runApp(const MockApp());

    class MockApp extends StatelessWidget {
      const MockApp({super.key});
      @override
      Widget build(BuildContext context) {
        final channel = WebSocketChannel.connect(Uri.parse('ws://localhost:8000/ws'));
        return MaterialApp(
          title: 'Anveil Mock',
          theme: ThemeData(colorSchemeSeed: Colors.indigo, useMaterial3: true),
          home: Scaffold(
            appBar: AppBar(title: const Text('Anveil Mock')),
            body: BoardLayout(channel: channel),
          ),
        );
      }
    }
""")


# ── board_layout.dart generator ───────────────────────────────────────────────

def _gen_board_layout_dart(components, img_w, img_h):
    aspect = img_w / img_h

    # Partition into visible (has x_pct) and non-visible
    visible   = [c for c in components if "x_pct" in c]
    invisible = [c for c in components if "x_pct" not in c]

    # Collect used non-visible types that have a panel widget
    panel_types = sorted({c["_type"] for c in invisible if c["_type"] in DART_IMPORTS})

    lines = [
        "import 'package:flutter/material.dart';",
        "import 'package:web_socket_channel/web_socket_channel.dart';",
        "import 'dart:convert';",
    ]
    for t in panel_types:
        lines.append(f"import 'components/{DART_IMPORTS[t]}.dart';")

    lines += [
        "",
        "class BoardLayout extends StatefulWidget {",
        "  final WebSocketChannel channel;",
        "  const BoardLayout({super.key, required this.channel});",
        "  @override State<BoardLayout> createState() => _BoardLayoutState();",
        "}",
        "",
        "class _BoardLayoutState extends State<BoardLayout> {",
        "  final Map<String, dynamic> _state = {};",
        "  final Map<String, bool> _pressed = {};",
        "",
        "  @override",
        "  void initState() {",
        "    super.initState();",
        "    widget.channel.stream.listen((raw) {",
        "      final msg = jsonDecode(raw as String) as Map<String, dynamic>;",
        "      if (msg['type'] == 'output') {",
        "        setState(() => _state[msg['component'] as String] = msg);",
        "      }",
        "    });",
        "  }",
        "",
        "  void _send(Map<String, dynamic> msg) {",
        "    widget.channel.sink.add(jsonEncode(msg));",
        "  }",
        "",
        "  // ── overlay helpers ──────────────────────────────────────",
        "",
        "  Widget _btnZone(double w, double h, String name,",
        "      double xPct, double yPct, double wPct, double hPct) {",
        "    final bw = w * wPct / 100;",
        "    final bh = h * hPct / 100;",
        "    final pressed = _pressed[name] ?? false;",
        "    return Positioned(",
        "      left: w * xPct / 100 - bw / 2,",
        "      top:  h * yPct / 100 - bh / 2,",
        "      width: bw, height: bh,",
        "      child: GestureDetector(",
        "        onTapDown: (_) {",
        "          setState(() => _pressed[name] = true);",
        "          _send({'type': 'input', 'component': name, 'event': 'press'});",
        "        },",
        "        onTapUp: (_) {",
        "          setState(() => _pressed[name] = false);",
        "          _send({'type': 'input', 'component': name, 'event': 'release'});",
        "        },",
        "        onTapCancel: () {",
        "          setState(() => _pressed[name] = false);",
        "          _send({'type': 'input', 'component': name, 'event': 'release'});",
        "        },",
        "        child: Container(",
        "          decoration: BoxDecoration(",
        "            color: pressed ? Colors.white.withOpacity(0.18) : Colors.transparent,",
        "            border: Border.all(",
        "              color: Colors.white.withOpacity(pressed ? 0.5 : 0.0), width: 1.5),",
        "            borderRadius: BorderRadius.circular(6),",
        "          ),",
        "        ),",
        "      ),",
        "    );",
        "  }",
        "",
        "  Widget _ledGlow(double w, double h, String name,",
        "      double xPct, double yPct, double wPct, double hPct, String imgFile) {",
        "    final on = _state[name]?['value'] == true;",
        "    final lw = w * wPct / 100;",
        "    final lh = h * hPct / 100;",
        "    return Positioned(",
        "      left: w * xPct / 100 - lw / 2,",
        "      top:  h * yPct / 100 - lh / 2,",
        "      width: lw, height: lh,",
        "      child: on",
        "          ? Image.asset('assets/leds/$imgFile', fit: BoxFit.fill)",
        "          : const SizedBox(),",
        "    );",
        "  }",
        "",
        "  @override",
        "  Widget build(BuildContext context) {",
        f"    const double _aspectRatio = {aspect:.4f};",
        "    return SingleChildScrollView(",
        "      padding: const EdgeInsets.all(16),",
        "      child: Column(",
        "        crossAxisAlignment: CrossAxisAlignment.start,",
        "        children: [",
        "          // ── Product image with interactive overlays ──────────────",
        "          AspectRatio(",
        "            aspectRatio: _aspectRatio,",
        "            child: LayoutBuilder(",
        "              builder: (context, constraints) {",
        "                final w = constraints.maxWidth;",
        "                final h = constraints.maxHeight;",
        "                return Stack(",
        "                  clipBehavior: Clip.hardEdge,",
        "                  children: [",
        "                    Positioned.fill(",
        "                      child: Image.asset('assets/product.png', fit: BoxFit.fill),",
        "                    ),",
    ]

    # Button tap zones
    lines.append("                    // buttons")
    for c in visible:
        if c["_type"] != "button":
            continue
        n = c["name"]
        x, y = c["x_pct"], c["y_pct"]
        wp, hp = c.get("w_pct", 13.0), c.get("h_pct", 26.0)
        lines.append(f"                    _btnZone(w, h, '{n}', {x}, {y}, {wp}, {hp}),")

    # LED glow overlays
    lines.append("                    // led glows")
    for c in visible:
        if c["_type"] != "simple_led":
            continue
        n = c["name"]
        x, y = c["x_pct"], c["y_pct"]
        wp, hp = c.get("w_pct", 6.0), c.get("h_pct", 10.0)
        lines.append(f"                    _ledGlow(w, h, '{n}', {x}, {y}, {wp}, {hp}, '{n}_on.png'),")

    lines += [
        "                  ],",
        "                );",
        "              },",
        "            ),",
        "          ),",
        "          const SizedBox(height: 16),",
    ]

    # Non-visible panel components
    if invisible:
        lines.append("          // ── Non-visible components panel ─────────────────")
        for c in invisible:
            t = c["_type"]
            n = c["name"]
            if t == "adc_in":
                vm = c.get("v_min", 3.0)
                vx = c.get("v_max", 4.2)
                lines.append(f"          const Text('ADC', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),")
                lines.append(f"          AdcInWidget(name: '{n}', onSend: _send, state: _state['{n}'], vMin: {vm}, vMax: {vx}),")
                lines.append("          const SizedBox(height: 12),")
            elif t == "usb":
                lines.append(f"          const Text('USB Log', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 13)),")
                lines.append(f"          UsbWidget(name: '{n}', onSend: _send, state: _state['{n}']),")
                lines.append("          const SizedBox(height: 12),")

    lines += [
        "        ],",
        "      ),",
        "    );",
        "  }",
        "}",
        "",
    ]
    return "\n".join(lines)


# ── main ─────────────────────────────────────────────────────────────────────

def main():
    parser = argparse.ArgumentParser(description="MAG — Mock Application Generator")
    parser.add_argument("--yaml", required=True, help="Path to product.yaml")
    parser.add_argument("--out",  required=True, help="Output directory")
    args = parser.parse_args()

    yaml_path = os.path.abspath(args.yaml)
    out_dir   = os.path.abspath(args.out)
    script_dir = os.path.dirname(__file__)
    lib_dir    = os.path.abspath(os.path.join(script_dir, "..", "components"))

    components = _load_components(yaml_path)
    used_types = sorted({c["_type"] for c in components})
    (img_w, img_h), product_img_path = _load_image_size(yaml_path)

    print(f"Loaded {len(components)} components, {len(used_types)} types: {', '.join(used_types)}")
    print(f"Product image: {img_w}×{img_h}px")

    # ── LED glow images ───────────────────────────────────────────────────────
    try:
        import PIL  # noqa: F401
        _gen_led_images(components, out_dir, img_w, img_h)
    except ImportError:
        print("  WARNING: Pillow not installed — skipping LED glow image generation")
        print("           pip install Pillow  to enable glow images")

    # ── Copy product image into Flutter assets ────────────────────────────────
    fe_assets = os.path.join(out_dir, "mock", "frontend", "assets")
    _mkdir(fe_assets)
    if os.path.exists(product_img_path):
        shutil.copy2(product_img_path, os.path.join(fe_assets, PRODUCT_IMAGE_NAME))
        print(f"  copied product image → mock/frontend/assets/")

    # ── Backend ───────────────────────────────────────────────────────────────
    be = os.path.join(out_dir, "mock", "backend")
    _write(os.path.join(be, "_send.py"),       _SEND_PY)
    _write(os.path.join(be, "board_server.py"), _BOARD_SERVER_PY)
    _write(os.path.join(be, "board.py"),        _gen_board_py(components))
    _write(os.path.join(be, "components", "__init__.py"), "")

    for t in used_types:
        _, mod_name = TYPE_CLASS[t]
        src = os.path.join(lib_dir, t, "backend", "component.py")
        dst = os.path.join(be, "components", f"{mod_name}.py")
        _copy(src, dst)
        print(f"  backend: {t}")

    # ── Frontend ──────────────────────────────────────────────────────────────
    fe = os.path.join(out_dir, "mock", "frontend")
    led_names = [c["name"] for c in components if c["_type"] == "simple_led" and "x_pct" in c]

    _write(os.path.join(fe, "pubspec.yaml"),          _gen_pubspec_yaml(led_names))
    _write(os.path.join(fe, "lib", "main.dart"),      _MAIN_DART)
    _write(os.path.join(fe, "lib", "board_layout.dart"),
           _gen_board_layout_dart(components, img_w, img_h))

    # Only panel-widget Dart files needed (adc_in, usb)
    for t in used_types:
        if t not in DART_IMPORTS:
            continue
        stem = DART_IMPORTS[t]
        src = os.path.join(lib_dir, t, "frontend", "widget.dart")
        dst = os.path.join(fe, "lib", "components", f"{stem}.dart")
        _copy(src, dst)
        print(f"  frontend widget: {t}")

    # ── Build script ──────────────────────────────────────────────────────────
    run_sh = os.path.join(out_dir, "build", "run_mock.sh")
    _write(run_sh, _RUN_MOCK_SH)
    os.chmod(run_sh, os.stat(run_sh).st_mode | stat.S_IXUSR | stat.S_IXGRP | stat.S_IXOTH)

    print(f"\nDone. Output → {out_dir}/mock/")
    print(f"Board.add() calls: {len(components)}")


if __name__ == "__main__":
    main()
