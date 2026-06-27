class DAC_Out:
    def __init__(self, pin, name="", **kwargs):
        raise NotImplementedError("nRF52840 has no HW DAC")

    @property
    def value(self):
        raise NotImplementedError("nRF52840 has no HW DAC")

    @value.setter
    def value(self, v):
        raise NotImplementedError("nRF52840 has no HW DAC")
