import _send as _send_module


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
    def value(self):
        return self._on

    @value.setter
    def value(self, v):
        if v:
            self.On()
        else:
            self.Off()
