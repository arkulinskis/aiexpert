from anvil import *

from ._anvil_designer import StageRowTemplate


class StageRow(StageRowTemplate):
    """A stage of a project in the list at the side. item = {id, n, title, done, on}. Raises x-open."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["tick"].innerHTML = '<i class="ic ic-check"></i>' if x["done"] else str(x["n"])
        n["title"].textContent = x["title"]
        n["sr"].textContent = ", done" if x["done"] else ""
        n["b"].classList.toggle("on", bool(x["on"]))
        n["b"].classList.toggle("done", bool(x["done"]))
        if x["on"]:
            n["b"].setAttribute("aria-current", "step")

    def open_click(self, event):
        self.parent.raise_event("x-open", stage=self.item["id"])
