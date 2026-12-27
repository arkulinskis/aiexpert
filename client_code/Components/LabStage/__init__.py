import json

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import LabStageTemplate


class LabStage(LabStageTemplate):
    """A lab engine (AX.lab) mounted on show, destroyed on hide. The engine is plain JS (sliders, tables, BM25, RRF),
    because rebuilding it on every slider move in the browser's Python would be far too slow.
    data = what the server sent for this lab (a dict; set it before `lab`). An engine that needs the server raises lab_ask(name, args);
    the page answers with reply(name, value), value None when it didn't work."""

    def __init__(self, **properties):
        self._lab = ""
        self._data = {}
        self._stop = None
        self._shown = False
        super().__init__(**properties)
        self._done_fn = anvil.js.report_exceptions(self._done)
        self._ask_fn = anvil.js.report_exceptions(self._ask)
        self.add_event_handler("show", self._on_show)
        self.add_event_handler("hide", self._on_hide)

    @property
    def lab(self):
        return self._lab

    @lab.setter
    def lab(self, value):
        self._lab = value or ""
        if self._shown:
            self._mount()

    @property
    def data(self):
        return self._data

    @data.setter
    def data(self, value):
        self._data = value or {}

    def _mount(self):
        self._unmount()
        if self._lab:
            self._stop = window.AX.lab(self.dom_nodes["box"], self._lab, self._done_fn, json.dumps(self._data), self._ask_fn)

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

    def _done(self, score, detail):
        self.raise_event("lab_done", score=score, detail=str(detail or "{}"))

    def _ask(self, name, args):
        self.raise_event("lab_ask", name=str(name), args=json.loads(str(args or "[]")))

    def reply(self, name, value):
        fn = getattr(self.dom_nodes["box"], "__reply", None)
        if fn:
            fn(name, None if value is None else window.JSON.parse(json.dumps(value)))

    def system(self):
        """The numbers now on screen in the "system" lab, as a dict (None in other labs)."""
        h = getattr(self.dom_nodes["box"], "__system", None)
        return json.loads(str(h.spec())) if h else None

    def set_system(self, spec):
        h = getattr(self.dom_nodes["box"], "__system", None)
        if h:
            h.set(json.dumps(spec))
