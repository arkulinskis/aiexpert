import json

from anvil import *
from anvil.js import window

from ._anvil_designer import StackTemplate


class Stack(StackTemplate):
    """A member's programs as towers, one plate per module (AX.stack in theme/assets/ax-nd.js).
    tracks = [{id, code, title, mods: [percent per module], cert}]. Every tower links to its program."""

    def __init__(self, **properties):
        self._tracks: list = []
        self._stop = None
        self._shown = False
        super().__init__(**properties)
        self.add_event_handler("show", self._on_show)
        self.add_event_handler("hide", self._on_hide)

    @property
    def tracks(self):
        return self._tracks

    @tracks.setter
    def tracks(self, value):
        self._tracks = list(value or [])
        if self._shown:
            self._mount()

    def _mount(self):
        self._unmount()
        if self._tracks:
            self._stop = window.AX.stack(self.dom_nodes["box"], json.dumps(self._tracks))

    def _unmount(self):
        if self._stop is not None:
            self._stop()
            self._stop = None

    def _on_show(self, **event_args):
        self._shown = True
        self._mount()

    def _on_hide(self, **event_args):
        self._shown = False
        self._unmount()
