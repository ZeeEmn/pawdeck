"""Makes this PC an accessory in Apple's Home app, for the Watch, iPhone, iPad and Siri.

Apple devices talk to it directly over your own network, encrypted, without any cloud service.
"""
import asyncio
import logging
import secrets

from pyhap.accessory import Accessory, Bridge
from pyhap.accessory_driver import AccessoryDriver
from pyhap.const import CATEGORY_FAN, CATEGORY_SWITCH

PORT = 51826
TOO_SIMPLE = {"12345678", "87654321", *(str(digit) * 8 for digit in range(10))}  # Apple refuses these


def new_code():
    while True:
        digits = f"{secrets.randbelow(10 ** 8):08d}"
        if digits not in TOO_SIMPLE:
            return f"{digits[:3]}-{digits[3:5]}-{digits[5:]}"


class PcBridge(Bridge):
    def setup_message(self):
        pass  # the library prints the code; the dashboard shows it instead

    def xhm_uri(self):
        """What the setup QR code says: the kind of accessory and its code, packed into one base 36 number."""
        number = self.category << 31 | 2 << 27 | int(self.driver.state.pincode.replace(b"-", b""))
        text = ""
        while number:
            number, digit = divmod(number, 36)
            text = "0123456789ABCDEFGHIJKLMNOPQRSTUVWXYZ"[digit] + text
        return f"X-HM://{text.rjust(9, '0')}{self.driver.state.setup_id}"


class Home:
    def __init__(self, state_file, name, address, port=PORT):
        self.state_file, self.name, self.address, self.port = state_file, name, address, port
        self.driver = self.bridge = None
        self.volume = self.speaker_on = self.mic = self.playing = None
        self.loudness = 30  # what "on" goes back to after "off"

    @property
    def running(self):
        return self.driver is not None

    @property
    def paired(self):
        return bool(self.driver and self.driver.state.paired)

    @property
    def setup_uri(self):
        return self.bridge.xhm_uri() if self.driver else ""

    async def start(self, code, actions, buttons):
        """actions: what to do for "volume", "microphone" and "playing". buttons: name -> what to do."""
        if self.driver:
            return
        driver = AccessoryDriver(address=self.address, port=self.port, persist_file=str(self.state_file),
                                 pincode=code.encode(), loop=asyncio.get_running_loop())
        self.bridge = PcBridge(driver, self.name)
        number = iter(range(2, 100))  # each accessory keeps its number, so rooms and automations survive restarts

        # A fan, not a light, so "turn on the lights" never touches your volume.
        speaker = Accessory(driver, "PC Volume", aid=next(number))
        speaker.category = CATEGORY_FAN
        service = speaker.add_preload_service("Fan", chars=["RotationSpeed"])

        def set_volume(percent):
            if percent > 0:
                self.loudness = percent
            actions["volume"](percent)

        def switch_speaker(on):
            if bool(on) != bool(self.volume.value):  # moving the slider also sends "on"; ignore that
                set_volume(self.loudness if on else 0)
        self.volume = service.configure_char("RotationSpeed", value=0, setter_callback=set_volume)
        self.speaker_on = service.configure_char("On", value=False, setter_callback=switch_speaker)
        self.bridge.add_accessory(speaker)

        self.mic = self.add_switch(driver, next(number), "PC Microphone", lambda on: actions["microphone"](not on))
        self.playing = self.add_switch(driver, next(number), "PC Music", lambda on: actions["playing"](bool(on)))
        for name, action in buttons.items():
            self.add_button(driver, next(number), name, action)
        driver.add_accessory(self.bridge)
        await driver.async_start()
        self.driver = driver

    def add_switch(self, driver, number, name, action):
        accessory = Accessory(driver, name, aid=number)
        accessory.category = CATEGORY_SWITCH
        switch = accessory.add_preload_service("Switch").configure_char("On", value=False, setter_callback=action)
        self.bridge.add_accessory(accessory)
        return switch

    def add_button(self, driver, number, name, action):
        """A switch that does something and then flips itself back off."""
        def pressed(on):
            if on:
                driver.loop.call_soon(action)
                driver.loop.call_later(1, switch.set_value, False)
        switch = self.add_switch(driver, number, name, pressed)

    async def stop(self):
        driver, self.driver = self.driver, None
        if driver:
            await driver.async_stop()

    def show(self, mixer, media):
        """Keep the Home app in step with the PC."""
        if not self.driver:
            return
        values = []
        if mixer:
            if mixer["master"] > 0:
                self.loudness = mixer["master"]
            values += [(self.volume, mixer["master"]), (self.speaker_on, mixer["master"] > 0), (self.mic, mixer["micMuted"] is False)]
        values.append((self.playing, bool(media and media["playing"])))
        for characteristic, value in values:
            if characteristic.value != value:
                characteristic.set_value(value)


logging.getLogger("pyhap").setLevel(logging.WARNING)
