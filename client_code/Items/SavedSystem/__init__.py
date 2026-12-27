from anvil import *

from ._anvil_designer import SavedSystemTemplate
from ... import ax, state


def _pc(x):
    """A share as "6%" or "6.5%"."""
    v = round(100 * x, 1)
    return "%d%%" % v if v == int(v) else "%.1f%%" % v


class SavedSystem(SavedSystemTemplate):
    """A saved system in the lab. item = {id, name, spec, result}. Raises x-load, x-update and x-delete with item=<row>."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r, n = self.item, self.dom_nodes
        s, x = r["spec"], r["result"]
        ax.set_text(n["name"], r["name"])
        for k in ("right", "wrong", "held"):
            ax.set_text(n[k], "%.1f" % (100 * x[k]))
            n["b_" + k].style.width = "%.2f%%" % (100 * x[k])
        parts = [_pc(x["recall"]) + (" found, your number" if s["own"] else " found"), "model wrong " + _pc(s["m"])]
        parts.append("lookup fails %s, %s" % (_pc(s["t"]), state.plural(s["retries"], "retry", "retries")) if s["tool"] else "no lookup")
        parts.append("check catches " + _pc(s["c"]) if s["check"] else "no check")
        ax.set_text(n["how"], " · ".join(parts))
        for b, what in ((self.load_button, "Open"), (self.update_button, "Replace with the numbers on screen:"), (self.delete_button, "Delete")):
            state.set_control_attr(b, "aria-label", "%s %s" % (what, r["name"]))

    def _tell(self, event):
        if self.parent is not None:
            self.parent.raise_event(event, row=self.item)

    @handle("load_button", "click")
    def load_button_click(self, **event_args):
        self._tell("x-load")

    @handle("update_button", "click")
    def update_button_click(self, **event_args):
        self._tell("x-update")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Delete \u201c%s\u201d?" % self.item["name"], buttons=[("Keep it", False), ("Delete", True)], role="app-dialog"):
            self._tell("x-delete")
