# MAG Agent Brief — Mock Application Generator
**Date:** 2026-06-23 | **Board:** XIAO nRF52840 Sense Plus

## Your role
Build `mag-mock-app-gen/` (component library + generator script), run the generator against the product YAML, and produce a runnable mock app under `examples/2026_06_23_mvp/`.

## Read these files first
1. `examples/2026_06_23_mvp/assets/schema/product.yaml` — canonical input
2. `docs/plans/2026_06_23_mvp_plan.md` §3 (interface contract), §4 (named access), §5 Phase 2 (MAG spec), §6 (directory layout)
3. `docs/sw-architecture.md` — MAG diagram (FastAPI + Flutter + WebSocket)

## Architecture

```
[ Flutter desktop app ]
        ↕ WebSocket ws://localhost:8000/ws
[ board_server.py (FastAPI) ]  ←→  [ board.py (component registry) ]
                                          ↑
                               [ app/code.py runs here (thread) ]
```

- `board_server.py` is the entry point. It imports `board.py`, starts the user's `app/code.py` in a background thread, then runs uvicorn.
- Component objects live in `board.py`. They are shared between the user code thread and the WebSocket handler — no locks needed for MVP (single-threaded GIL protects dict access).
- Frontend events (button press) → WebSocket → board_server dispatches to `component.handle_event()`
- App code calls `led.On()` → component calls `_ws_send()` → asyncio broadcast to Flutter

## Component types to implement (skip DNP components entirely)
From product.yaml non-DNP: `button`, `simple_led`, `passive_piezo`, `gp_output`, `adc_in`
Special: `usb` (for USB logging mock)
Skip entirely: `qspi_flash`, `reset_button`, `lipo_charger` (no mock widget)

## Directory structure
```
mag-mock-app-gen/
├── source/generate.py
└── components/
    ├── button/{backend/component.py, frontend/widget.dart}
    ├── simple_led/{backend/component.py, frontend/widget.dart}
    ├── passive_piezo/{backend/component.py, frontend/widget.dart}
    ├── gp_output/{backend/component.py, frontend/widget.dart}
    ├── adc_in/{backend/component.py, frontend/widget.dart}
    └── usb/{backend/component.py, frontend/widget.dart}
```
All directories already exist.

## Backend component interface

Each `component.py` exports one class. Constructor signature: `__init__(self, name, **kwargs)`. Components use a module-level `_ws_send` function (set by `board_server.py` after the asyncio loop starts).

```python
# mag-mock-app-gen/components/button/backend/component.py
class Button:
    def __init__(self, name, **kwargs):
        self.name = name
        self.is_pressed = False
        self._push_cbs = []
        self._release_cbs = []

    def on_push(self, cb): self._push_cbs.append(cb)
    def on_release(self, cb): self._release_cbs.append(cb)
    def update(self): pass  # no-op in mock

    def handle_event(self, event, payload=None):
        if event == "press":
            self.is_pressed = True
            for cb in self._push_cbs: cb()
        elif event == "release":
            self.is_pressed = False
            for cb in self._release_cbs: cb()
```

```python
# simple_led/backend/component.py
import mag_mock_app_gen_send as _send_module  # injected by board_server

class SimpleLED:
    def __init__(self, name, color="green", **kwargs):
        self.name = name
        self.color = color
        self._on = False

    def On(self):
        self._on = True
        _send_module.send({"type": "output", "component": self.name, "event": "set", "value": True})

    def Off(self):
        self._on = False
        _send_module.send({"type": "output", "component": self.name, "event": "set", "value": False})

    @property
    def value(self): return self._on

    @value.setter
    def value(self, v):
        if v: self.On()
        else: self.Off()
```

Use a **send-module injection pattern** to avoid circular imports: create a tiny `_send.py` module in the generated output with a `send(msg)` function. `board_server.py` sets `_send.send = _sync_send` after the loop starts. Component files import from `_send`.

```python
# Generated mock/backend/_send.py
def send(msg):
    pass  # replaced at startup by board_server
```

```python
# In board_server.py startup:
import _send as _send_module
_send_module.send = _sync_send
```

This avoids passing callbacks at construction time.

## passive_piezo backend: try simpleaudio, fall back gracefully
```python
try:
    import simpleaudio as sa, numpy as np, math
    _HAS_AUDIO = True
except ImportError:
    _HAS_AUDIO = False

class PassivePiezo:
    def Start(self, freq_hz, duty_on=50):
        _send_module.send({"type":"output","component":self.name,"event":"beep","freq":freq_hz})
        if _HAS_AUDIO:
            sr = 44100
            t = np.linspace(0, 0.3, int(sr * 0.3), endpoint=False)
            wave = (np.sin(2 * math.pi * freq_hz * t) * 32767).astype(np.int16)
            sa.play_buffer(wave, 1, 2, sr)
```

## adc_in backend: slider-driven voltage
```python
class ADCIn:
    def __init__(self, name, v_min=3.0, v_max=4.2, **kwargs):
        self.name = name
        self.v_min = v_min; self.v_max = v_max
        self.voltage = (v_min + v_max) / 2

    def Measure(self):
        _send_module.send({"type":"output","component":self.name,"event":"read_response","voltage":self.voltage})
        return self.voltage

    @property
    def percent(self):
        return max(0.0, min(1.0, (self.voltage - self.v_min) / (self.v_max - self.v_min)))

    def handle_event(self, event, payload=None):
        if event == "set_voltage" and payload is not None:
            self.voltage = float(payload)
```

## Generated board_server.py structure
```python
import asyncio, json, threading, importlib.util, os
from fastapi import FastAPI, WebSocket, WebSocketDisconnect
import uvicorn

app = FastAPI()
_clients = []
_loop = None

async def _ws_broadcast(msg):
    data = json.dumps(msg)
    for ws in list(_clients):
        try: await ws.send_text(data)
        except: _clients.remove(ws)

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
    spec = importlib.util.spec_from_file_location("code", "app/code.py")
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
                if hasattr(comp, "handle_event"):
                    comp.handle_event(msg["event"], msg.get("payload"))
    except WebSocketDisconnect:
        if websocket in _clients: _clients.remove(websocket)

if __name__ == "__main__":
    uvicorn.run("board_server:app", host="0.0.0.0", port=8000, reload=False)
```

## Generated board.py (mock side)
```python
# Generated by MAG — mock Board registry (semantic layer only, no pins)
class Board:
    _registry = {}

    @classmethod
    def add(cls, component): cls._registry[component.name] = component

    @classmethod
    def get(cls, name): return cls._registry[name]

board = Board()

# One Board.add(...) per non-DNP component (only types with mock support)
# example:
from components.button import Button
_btn_bt = Button(name="btn_bt")
Board.add(_btn_bt)
# ...
```

## WebSocket protocol
```json
// Frontend → Backend
{"type": "input", "component": "btn_tap_0", "event": "press"}
{"type": "input", "component": "btn_tap_0", "event": "release"}
{"type": "input", "component": "battery",   "event": "set_voltage", "payload": 3.7}

// Backend → Frontend
{"type": "output", "component": "led_tap_0", "event": "set",           "value": true}
{"type": "output", "component": "buzzer",    "event": "beep",           "freq": 440}
{"type": "output", "component": "battery",   "event": "read_response",  "voltage": 3.7}
{"type": "output", "component": "usb",       "event": "log",            "message": "boot ok"}
```

## Flutter frontend

### pubspec.yaml
```yaml
name: mock_app
description: Anveil mock — generated
publish_to: none
version: 1.0.0+1
environment:
  sdk: '>=3.0.0 <4.0.0'
  flutter: ">=3.10.0"
dependencies:
  flutter:
    sdk: flutter
  web_socket_channel: ^2.4.0
dev_dependencies:
  flutter_test:
    sdk: flutter
  flutter_lints: ^3.0.0
flutter:
  uses-material-design: true
```

### main.dart — connects WebSocket, passes channel to board_layout
```dart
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
```

### board_layout.dart — generated, lists all component widgets
```dart
import 'package:flutter/material.dart';
import 'package:web_socket_channel/web_socket_channel.dart';
import 'dart:convert';
import 'components/button.dart';
import 'components/simple_led.dart';
// ... other imports ...

class BoardLayout extends StatefulWidget {
  final WebSocketChannel channel;
  const BoardLayout({super.key, required this.channel});
  @override State<BoardLayout> createState() => _BoardLayoutState();
}

class _BoardLayoutState extends State<BoardLayout> {
  final Map<String, dynamic> _state = {};

  @override
  void initState() {
    super.initState();
    widget.channel.stream.listen((raw) {
      final msg = jsonDecode(raw as String) as Map<String, dynamic>;
      if (msg['type'] == 'output') {
        setState(() => _state[msg['component'] as String] = msg);
      }
    });
  }

  void _send(Map<String, dynamic> msg) {
    widget.channel.sink.add(jsonEncode(msg));
  }

  @override
  Widget build(BuildContext context) {
    return SingleChildScrollView(
      padding: const EdgeInsets.all(16),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Buttons section — one ButtonWidget per button component from YAML
          const Text('Buttons', style: TextStyle(fontWeight: FontWeight.bold)),
          // ... ButtonWidget(name: "btn_bt", onSend: _send, state: _state["btn_bt"]) ...
          const SizedBox(height: 16),
          // LEDs section
          const Text('LEDs', style: TextStyle(fontWeight: FontWeight.bold)),
          // ... SimpleLedWidget(...) ...
          // etc.
        ],
      ),
    );
  }
}
```

### Component widgets (Dart)
- **button**: `GestureDetector` → `onTapDown` sends `press`, `onTapUp`/`onTapCancel` sends `release`. Shows colored rounded rect with label.
- **simple_led**: Circle Container. Color map: red→Colors.red, green→Colors.green, blue→Colors.blue, yellow→Colors.yellow, purple→`Color(0xFF800080)`. Grey when OFF.
- **passive_piezo**: Icon(Icons.volume_up) with animation on `beep` event.
- **gp_output**: Small square indicator, amber=ON grey=OFF.
- **adc_in**: `Slider` widget, sends `set_voltage` on change. Shows voltage label.
- **usb**: `ListView` of log strings, updates on `log` event.

## generate.py interface
```bash
python source/generate.py --yaml <path/to/product.yaml> --out <output_dir>
```

Output structure under `<out>/`:
```
mock/backend/_send.py
mock/backend/board_server.py
mock/backend/board.py
mock/backend/components/<type>.py   (copied from component library, one per used type)
mock/frontend/pubspec.yaml
mock/frontend/lib/main.dart
mock/frontend/lib/board_layout.dart
mock/frontend/lib/components/<type>.dart
build/run_mock.sh
```

### run_mock.sh
```bash
#!/bin/bash
set -e
cd "$(dirname "$0")/.."
ANVEIL_MOCK=1 uvicorn mock.backend.board_server:app --host 0.0.0.0 --port 8000 &
BACKEND_PID=$!
sleep 1
cd mock/frontend && flutter run -d macos &
FLUTTER_PID=$!
trap "kill $BACKEND_PID $FLUTTER_PID 2>/dev/null" EXIT
wait
```

## Run the generator
```bash
pip install pyyaml fastapi uvicorn
python mag-mock-app-gen/source/generate.py \
  --yaml examples/2026_06_23_mvp/assets/schema/product.yaml \
  --out examples/2026_06_23_mvp
```

## Verify
- Generator exits 0
- `python -m py_compile examples/2026_06_23_mvp/mock/backend/board_server.py` passes
- `python -m py_compile examples/2026_06_23_mvp/mock/backend/board.py` passes
- `examples/2026_06_23_mvp/mock/frontend/pubspec.yaml` exists and is valid YAML
