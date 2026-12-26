from anvil import *

from ._anvil_designer import IvCritTemplate
from ... import ax

HOW = {"asked": ("You asked", "ui-badge good"), "hint": ("With a hint", "ui-badge warn"), "missed": ("Never asked", "ui-badge bad")}


class IvCrit(IvCritTemplate):
    """A question that decided the design. item = {topic, ask, why, fact, how: asked | hint | missed}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        n = self.dom_nodes
        for k in ("topic", "ask", "why", "fact"):
            ax.set_text(n[k], self.item[k])
        text, cls = HOW[self.item["how"]]
        ax.set_text(n["how"], text)
        n["how"].className = cls
