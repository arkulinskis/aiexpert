import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import WorkTemplate
from ... import ax, state


class Work(WorkTemplate):
    """#work/<code>: a project its owner published (get_work). Public. Prints as a portrait page; Copy as text gives Markdown for a blog or a repository."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        r = anvil.server.call("get_work", args[0] if args else "")
        ok = bool(r.get("ok"))
        self.page_part.visible, self.missing_part.visible = ok, not ok
        if not ok:
            return
        self.r, n = r, self.dom_nodes
        ax.title(r["title"])
        ax.set_text(n["title"], r["title"])
        ax.set_text(n["by"], "By %s, %s" % (r["author"], ax.date(r["published"], "long")))
        self.sample_label.visible = r["sample"]
        n["mine"].hidden = not r["mine"]
        n["link"].hidden = not r["link"]
        if r["link"]:
            n["link"].setAttribute("href", r["link"])
        last = r["stages"][-1]["rows"]
        ax.set_text(n["summary"], last[0]["a"] if last else "")
        stages = [dict(s, rows=s["rows"][1:] if s["id"] == "story" else s["rows"], numbers=r["numbers"] if s["id"] == "measure" else None) for s in r["stages"]]
        self.stages: list = [dict(s, title="Looking back" if s["id"] == "story" else s["title"]) for s in stages if s["rows"]]
        self.stages_panel.items = self.stages

    @handle("print_button", "click")
    def print_button_click(self, **event_args):
        window.print()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        r = self.r
        out = ["# " + r["title"], "By %s, %s" % (r["author"], ax.date(r["published"], "long")), str(self.dom_nodes["summary"].textContent)]
        for s in self.stages:
            out.append("## " + s["title"])
            for x in s["rows"]:
                out += ["**%s**" % x["q"], x["a"]]
            d = s.get("numbers")
            if d:
                out.append("Test set: %d answers labelled by the author, %d of them good." % (d["labelled"], d["good"]))
        window.navigator.clipboard.writeText("\n\n".join(out) + "\n")
        state.toast("Copied as Markdown text", "ok")
