from qtoggleserver.core import ports as core_ports
from qtoggleserver.core.typing import NullablePortValue, PortValue
from qtoggleserver.utils import json as json_utils
from RPi import GPIO


class RPiGPIO(core_ports.Port):
    TYPE = core_ports.TYPE_BOOLEAN

    ADDITIONAL_ATTRDEFS = {
        "output": {
            "display_name": "Is Output",
            "description": "Controls the port direction.",
            "type": "boolean",
            "modifiable": True,
            "group": "General",
            "order": 280,
        },
        "pull": {
            "display_name": "Pull Mode",
            "description": "Configures port's pull resistors.",
            "type": "string",
            "modifiable": True,
            "choices": [
                {"value": "off", "display_name": "Off"},
                {"value": "up", "display_name": "Pull-up"},
                {"value": "down", "display_name": "Pull-down"},
            ],
            "group": "General",
            "order": 285,
        },
    }

    _PULL_GPIO_MAPPING = {None: GPIO.PUD_OFF, False: GPIO.PUD_DOWN, True: GPIO.PUD_UP}

    _PULL_VALUE_MAPPING = {None: "off", True: "up", False: "down", "off": None, "up": True, "down": False}

    def __init__(self, no: int, def_value: bool | None = None, def_output: bool | None = None) -> None:
        self._no: int = no
        self._def_value: bool | None = def_value  # also plays the role of pull setup

        # The default i/o state
        if def_output is None:
            def_output = GPIO.gpio_function(self._no) == GPIO.OUT

        self._def_output: bool = def_output

        super().__init__(port_id=f"gpio{no}")

    async def handle_enable(self) -> None:
        self._configure(self._def_output, self._def_value)

    async def read_value(self) -> NullablePortValue:
        return GPIO.input(self._no) == 1

    async def write_value(self, value: PortValue) -> None:
        self.debug("writing output value %s", json_utils.dumps(value))
        GPIO.output(self._no, value)

    async def attr_is_writable(self) -> bool:
        return await self.attr_is_output()

    async def attr_set_output(self, output: bool) -> None:
        if not self.is_enabled():
            self._def_output = output
            return

        self._configure(output, self._def_value)

    async def attr_is_output(self) -> bool:
        return GPIO.gpio_function(self._no) == GPIO.OUT

    async def attr_get_pull(self) -> str:
        return self._PULL_VALUE_MAPPING[self._def_value]

    async def attr_set_pull(self, pull: str) -> None:
        self._def_value = self._PULL_VALUE_MAPPING[pull]
        if self.is_enabled() and GPIO.gpio_function(self._no) != GPIO.OUT:
            self._configure(output=False, def_value=self._def_value)

    def _configure(self, output: bool, def_value: bool | None) -> None:
        if output:
            def_value = def_value or False  # def_value can be None
            self.debug("configuring as output (initial=%s)", str(def_value).lower())
            GPIO.setup(self._no, GPIO.OUT, initial=def_value)
        else:
            self.debug("configuring as input (pull=%s)", self._PULL_VALUE_MAPPING[def_value])
            GPIO.setup(self._no, GPIO.IN, pull_up_down=self._PULL_GPIO_MAPPING[def_value])
