from anvil import *

from ._anvil_designer import IvMineTemplate
from ... import ax, state

STAGES = {"ask": "Asking questions", "design": "Writing the design", "twist": "At the curveball", "debrief": "Debrief open"}


class IvMine(IvMineTemplate):
    """One of the member's interviews. Delete raises x-delete with ref=<id>."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r = self.item
        n = self.dom_nodes
        n["a"].setAttribute("href", "#interview/" + r["id"])
        ax.set_text(n["a"], r["title"])
        what = STAGES.get(r["stage"]) or "Asked %d of 4 decisive questions · rated yourself %d%%" % (r["asked_well"], r["score"])
        ax.set_text(n["what"], "%s · %s" % (ax.date(r["started"]), what))
        state.set_control_attr(self.delete_button, "aria-label", "Delete the interview %s of %s" % (r["title"], ax.date(r["started"])))

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Delete this interview and what you wrote in it?", buttons=[("Keep it", False), ("Delete", True)], role="app-dialog") and self.parent is not None:
            self.parent.raise_event("x-delete", ref=self.item["id"])
