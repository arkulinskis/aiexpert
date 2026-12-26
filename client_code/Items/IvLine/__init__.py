from anvil import *

from ._anvil_designer import IvLineTemplate
from ... import ax


class IvLine(IvLineTemplate):
    """One question and its answers in the interview. item = {q, a: [text], hint}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        n = self.dom_nodes
        ax.set_text(n["q"], self.item["q"])
        ax.set_text(n["a"], " ".join(self.item["a"]))
        n["hint"].hidden = not self.item.get("hint")
