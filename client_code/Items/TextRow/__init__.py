from anvil import *

from ._anvil_designer import TextRowTemplate


class TextRow(TextRowTemplate):
    """One line of a list that leads somewhere. item = {title, sub, end (small text at the right), href, good (end in green)}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        i, n = self.item, self.dom_nodes
        n["a"].setAttribute("href", i["href"])
        n["title"].textContent = i.get("title") or ""
        n["sub"].textContent = i.get("sub") or ""
        n["sub"].hidden = not i.get("sub")
        n["end"].textContent = i.get("end") or ""
        n["end"].className = "ui-badge good" if i.get("good") else "muted small"
        n["end"].hidden = not i.get("end")
