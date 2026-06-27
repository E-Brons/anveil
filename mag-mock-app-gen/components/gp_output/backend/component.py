import _send as _send_module


class GpOutput:
    def __init__(self, name, **kwargs):
        self.name = name
        self._on = False

    def On(self):
        self._on = True
        _send_module.send({"type": "output", "component": self.name, "event": "gp_set", "value": True})

    def Off(self):
        self._on = False
        _send_module.send({"type": "output", "component": self.name, "event": "gp_set", "value": False})

    @property
    def value(self):
        return self._on

    @value.setter
    def value(self, v):
        if v:
            self.On()
        else:
            self.Off()
