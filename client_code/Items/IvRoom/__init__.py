from anvil import *

from ._anvil_designer import IvRoomTemplate
from ... import ax, state


class IvRoom(IvRoomTemplate):
    """One interview room. item = {id, title, opening, free, open, resume, done}. Start raises x-start with room=<id>."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r = self.item
        n = self.dom_nodes
        ax.set_text(n["title"], r["title"])
        ax.set_text(n["opening"], "\u201c%s\u201d" % r["opening"])
        note = "Free" if r["free"] else ("" if r["open"] else "Lifetime access")
        if r.get("done"):
            note = "Best %d%%" % r["done"] + (" · " + note if note else "")
        ax.set_text(n["note"], note)
        self.start_button.text = "Continue" if r.get("resume") else ("Again" if r.get("done") else "Start")
        state.set_control_attr(self.start_button, "aria-label", "%s: %s" % (self.start_button.text, r["title"]))

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        if self.parent is not None:
            self.parent.raise_event("x-start", room=self.item)
