from anvil import *

from ._anvil_designer import FreshRowTemplate
from ... import ax


class FreshRow(FreshRowTemplate):
    """One module in the freshness ledger. item = {id, title, facts, reread, links, unreached, ages}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        r = self.item
        n = self.dom_nodes
        n["a"].setAttribute("href", "#module/" + r["id"])
        ax.set_text(n["a"], r["title"])
        ax.set_text(n["facts"], ax.date(r["facts"], "long") if r["reread"] else "As written, " + ax.date(r["facts"], "month"))
        n["facts"].className = "new" if r["reread"] else ""
        ax.set_text(n["links"], "All opened" if not r["unreached"] else "%d not opened" % len(r["unreached"]))
        ax.set_text(n["ages"], r["ages"] or "Ideas that change slowly.")
