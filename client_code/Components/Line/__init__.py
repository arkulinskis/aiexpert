import json

import anvil.js
from anvil import *
from anvil.js import window

from ._anvil_designer import LineTemplate


class Line(LineTemplate):
    """The Line (AX.line in theme/assets/ax-nd.js): a request travelling through search, ranking, the model, a lookup and
    a check, with live numbers. Mounted when shown, cleaned up when hidden. Drawing and arithmetic are plain JS."""

    def __init__(self, **properties):
        self._handle = None
        super().__init__(**properties)
        self.add_event_handler("show", self._on_show)
        self.add_event_handler("hide", self._on_hide)

    def _on_show(self, **event_args):
        if self._handle is None:
            self._handle = window.AX.line(self.dom_nodes["box"], window.JSON.parse(json.dumps({"mode": "hero"})))

    def _on_hide(self, **event_args):
        if self._handle is not None:
            self._handle.destroy()
            self._handle = None
