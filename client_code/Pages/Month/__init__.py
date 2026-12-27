from anvil import *

from ._anvil_designer import MonthTemplate
from ... import ax, state


class Month(MonthTemplate):
    """#month: the incident of the month (get_month), an invented story chosen by date. #month/<id>: another of the twelve.
    Three questions, checked together on the server (answer_month); a member's best result is kept."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        r = state.call("get_month", args[0] if args else None, ax.today())
        self.body.visible = bool(r)
        if not r:
            self.hero.set(fig="security", title="Incident of the month", crumbs=[["#cases", "Incident files"], [None, "Not found"]])
            return
        x = self.x = r["item"]
        ax.title(x["title"])
        self.hero.set(fig=ax.TRACK_FIG.get(x["module"]["id"].split("-")[0]), title=x["title"], lead="", crumbs=[["#cases", "Incident files"], [None, "This month" if x["current"] else x["month"]]],
                      meta=[["calendar", "Incident of the month, " + x["month"]], ["clock", "4 min"]])
        n = self.dom_nodes
        ax.set_text(n["story"], x["story"])
        ax.set_text(n["company"], "%s is invented, and so is everything that happens to it." % x["company"])
        self.clues_panel.items = x["clues"]
        self.steps: list = [dict(s, i=i, picked=None, right=None) for i, s in enumerate(x["steps"])]
        self.steps_panel.items = self.steps
        self.after_box.visible = False
        self.again_button.visible = False
        ax.set_text(n["case_text"], "%s: %s" % (x["case"]["company"], x["case"]["title"]))
        n["case_link"].setAttribute("href", "#cases/" + x["case"]["id"])
        n["mod_link"].setAttribute("href", "#module/" + x["module"]["id"])
        ax.set_text(n["mod_link"], x["module"]["title"])
        self.others_panel.items = [{"title": o["title"], "sub": o["month"] + (", this month" if o["now"] else ""), "href": "#month/" + o["id"],
                                    "end": "%d of 3" % round(o["score"] * 3 / 100.0) if o["score"] is not None else "", "good": o["score"] == 100}
                                   for o in r["others"] if o["id"] != x["id"]]
        self.signed_in = r["signed_in"]

    @handle("check_button", "click")
    def check_button_click(self, **event_args):
        r = state.call("answer_month", self.x["id"], [s["picked"] if s["picked"] is not None else -1 for s in self.steps], ax.today())
        if not r:
            return
        for s, right in zip(self.steps, r["right"]):
            s["right"] = right
        self.steps_panel.items = self.steps
        self.check_button.visible, self.again_button.visible, self.after_box.visible = False, True, True
        self.result_label.text = {3: "All three right.", 2: "Two of three.", 1: "One of three.", 0: "None yet. The right answers are marked."}[r["n"]] + (
            " +%d XP" % r["xp"] if r["xp"] else "" if self.signed_in else " Create a free account to keep your results.")

    @handle("again_button", "click")
    def again_button_click(self, **event_args):
        self.steps = [dict(s, picked=None, right=None) for s in self.steps]
        self.steps_panel.items = self.steps
        self.check_button.visible, self.again_button.visible, self.after_box.visible = True, False, False
        self.result_label.text = ""

    @handle("", "show")
    def form_show(self, **event_args):
        state.live(self.result_label)
