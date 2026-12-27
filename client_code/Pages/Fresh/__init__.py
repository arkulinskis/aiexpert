import anvil.server
from anvil import *

from ._anvil_designer import FreshTemplate
from ... import ax


class Fresh(FreshTemplate):
    """#fresh (public): the freshness ledger from get_freshness: what changed lately, then every module with the day its
    facts were read against the sources, whether its links opened, and what goes out of date first."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        d = anvil.server.call("get_freshness")
        self.hero.set(fig="evals", title="How fresh is this?",
                      lead="AI facts go stale in months. This page says when each module was checked, what changed, and what to look up again before you rely on it.",
                      crumbs=[["#tracks", "Programs"], [None, "Freshness"]],
                      meta=[["check", "%d of %d source links opened on %s" % (d["opened"], d["sources"], ax.date(d["links"], "long"))]])
        q = d["quarter"]
        ax.set_text(self.dom_nodes["q_h"], "What changed this quarter" if q["current"] else "What changed last")
        ax.set_text(self.dom_nodes["q_p"], ("%s: %d corrections in %d modules, and %d modules read again from their sources." if q["current"] else
                    "Nothing has changed this quarter so far. The last changes were in %s: %d corrections in %d modules, and %d modules read again.") % (q["name"], q["changes"], q["modules"], len(q["read"])))
        self.changes_panel.items = [dict(c, text="%s: %s" % (ax.date(c["date"]), c["text"])) for c in d["changes"]]
        self.tracks_panel.items = d["tracks"]
        self.unreached_panel.items = ["%s: %s." % (u["label"], u["reason"]) for u in d["unreached"]]
