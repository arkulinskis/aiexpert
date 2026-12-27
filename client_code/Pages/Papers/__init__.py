from anvil import *

from ._anvil_designer import PapersTemplate
from ... import ax, state


class Papers(PapersTemplate):
    """#papers: real papers on one page each (get_papers). #papers/<id>: what it found, what to do with it on Monday and when not to (get_paper)."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.list_part.visible, self.one_part.visible = not args, False
        if not args:
            d = state.call("get_papers")
            self.hero.set(fig="rag", title="Paper to practice", lead="Research worth your time, on one page each: what they found, what to try on Monday, and when to leave it alone.",
                          crumbs=[["#library", "The Library"], [None, "Papers"]], meta=[["book", "%d papers, opened on %s" % (len(d["papers"]), ax.date(d["read_on"], "long"))]])
            self.papers_panel.items = [{"title": p["title"], "sub": p["one"], "end": p["when"].split(",")[0], "href": "#papers/" + p["id"]} for p in d["papers"]]
            return
        r = state.call("get_paper", args[0])
        if not r:
            self.hero.set(fig="rag", title="Paper not found", crumbs=[["#papers", "Papers"], [None, "Not found"]])
            return
        p, n = r["paper"], self.dom_nodes
        ax.title(p["title"])
        self.one_part.visible = True
        self.hero.set(fig=ax.TRACK_FIG.get(p["modules"][0]["id"].split("-")[0]), title=p["title"], lead=p["one"], crumbs=[["#papers", "Papers"], [None, p["authors"]]], meta=[["pen", p["authors"]], ["calendar", p["when"]]])
        self.found_panel.items, self.monday_panel.items = p["found"], p["monday"]
        ax.set_text(n["avoid"], p["avoid"])
        n["link"].setAttribute("href", p["url"])
        ax.set_text(n["read"], ("We read the paper on %s." if p["read"] == "full" else "We read its abstract on %s, not the whole paper, so this page stays with what the abstract says.") % ax.date(p["read_on"], "long"))
        self.mods_panel.items = p["modules"]
        n["next"].setAttribute("href", "#papers/" + r["next"]["id"])
        ax.set_text(n["next_t"], "Next: " + r["next"]["title"])
