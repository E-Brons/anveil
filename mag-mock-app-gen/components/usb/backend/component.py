import _send as _send_module
from collections import deque

_RING_SIZE = 200


class Usb:
    def __init__(self, name, **kwargs):
        self.name = name
        self._ring = deque(maxlen=_RING_SIZE)

    def log(self, msg):
        self._ring.append(str(msg))
        _send_module.send({"type": "output", "component": self.name, "event": "log", "message": str(msg)})
