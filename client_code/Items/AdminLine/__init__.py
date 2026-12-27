from anvil import *

from ._anvil_designer import AdminLineTemplate


class AdminLine(AdminLineTemplate):
    """A row on the admin page with one button. item = {title, sub, href, button, ...}. Raises x-act with the item."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["a"].textContent = x["title"]
        if x.get("href"):
            n["a"].setAttribute("href", x["href"])
        n["sub"].textContent = x["sub"]
        self.act_button.text = x["button"]

    @handle("act_button", "click")
    def act_button_click(self, **event_args):
        self.parent.raise_event("x-act", row=self.item)
