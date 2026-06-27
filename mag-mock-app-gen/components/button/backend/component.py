class Button:
    def __init__(self, name, **kwargs):
        self.name = name
        self.is_pressed = False
        self._push_cbs = []
        self._release_cbs = []

    def on_push(self, cb):
        self._push_cbs.append(cb)

    def on_release(self, cb):
        self._release_cbs.append(cb)

    def update(self):
        pass

    def handle_event(self, event, payload=None):
        if event == "press":
            self.is_pressed = True
            for cb in self._push_cbs:
                cb()
        elif event == "release":
            self.is_pressed = False
            for cb in self._release_cbs:
                cb()
