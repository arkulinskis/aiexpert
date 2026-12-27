import json

import anvil.js
import anvil.server
from anvil import *

from ._anvil_designer import LabsTemplate
from ... import ax, lifetime, state


class Labs(LabsTemplate):
    """#labs: the list of labs (get_labs). #labs/<id>: one lab (get_lab) in the LabStage engine; when the learner
    reaches the goal, members' runs are saved (save_lab_run) with XP the first time. Visitors can play every lab.
    #labs/system also keeps the member's own systems (Systems.py) so they can be compared.
    #labs/broken/<system> and #labs/review/<pull request> open one exercise; ASK is the list of server functions an engine may use."""

    ASK = {"broken_hand_in": True, "broken_answer": True, "review_answer": True,      # True: gets the member's day as the last argument
           "my_eval_sets": False, "get_eval_set": False, "save_eval_set": False, "delete_eval_set": False}

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.lab_id = args[0] if args else ""
        self.part = args[1] if len(args) > 1 else ""
        self.sets = {"n": 0, "limit": 3}
        self._saved = False
        self.kept: list = []
        self.limit = 1
        if self.lab_id:
            self._one()
        else:
            self._all()

    def _all(self):
        self.lab_box.visible, self.missing_box.visible = False, False
        self.hero.set(fig="rag", title="Labs: break it, fix it, prove it",
                      lead="Repair assistants that fail, review code with traps in it, and turn the knobs of search, cost, agents and permissions until the numbers make sense.",
                      crumbs=[["#tracks", "Programs"], [None, "Labs"]])
        d = anvil.server.call("get_labs")
        self.labs_panel.items = d["labs"]

    def _one(self):
        self.list_box.visible = False
        r = anvil.server.call("get_lab", self.lab_id)
        if not r.get("ok"):
            self.lab_box.visible = False
            self.hero.set(title="Lab not found", crumbs=[["#labs", "Labs"], [None, "Not found"]])
            return
        self.missing_box.visible = False
        x = r["lab"]
        self.signed_in = r["signed_in"]
        ax.title(x["title"])
        self.hero.set(fig=x["fig"], title=x["title"], lead=x["blurb"],
                      crumbs=[["#labs", "Labs"], [None, x["title"]]],
                      meta=[["clock", "About %d min" % x["minutes"]], ["book", x["track_title"]]])
        self.goal_label.text = x["goal"]
        self.best_label.visible = x.get("best") is not None
        self.best_label.text = "Completed" if x.get("best") is not None else ""
        n = self.dom_nodes
        n["module_link"].setAttribute("href", "#module/" + x["module"])
        ax.set_text(n["module_text"], "Read: " + x["module_title"])
        n["module_link"].hidden = x["id"] in ("broken", "review")     # each exercise names its own lesson, after the answer
        self.stage.data = dict(r.get("data") or {}, open=self.part)
        self.stage.lab = x["id"]
        self.keep_box.visible = x["id"] == "system"
        if self.keep_box.visible:
            for ev, fn in (("x-load", self._load_system), ("x-update", self._update_system), ("x-delete", self._delete_system)):
                self.saved_panel.add_event_handler(ev, fn)
            self.keep_form.visible, self.keep_guest.visible = self.signed_in, not self.signed_in
            if self.signed_in:
                self._systems()

    # ---- the member's own systems
    def _systems(self):
        d = state.call("my_systems")
        if not d:
            return
        self.kept, self.limit = d["items"], d["limit"]
        self.saved_panel.items = d["items"]
        self.none_saved.visible = not d["items"]
        ax.set_text(self.dom_nodes["kept"], "%d of %d saved" % (len(d["items"]), d["limit"]))

    @handle("keep_button", "click")
    def keep_button_click(self, **event_args):
        if len(self.kept) >= self.limit and self.limit < 2 and not lifetime.gate("Saving more than one system", was_free=True):
            return
        r = state.call("save_system", self.system_name.text or "", self.stage.system())
        if r:
            self.system_name.text = ""
            state.toast("Saved", "ok")
            self._systems()

    def _load_system(self, row, **event_args):
        self.stage.set_system(row["spec"])
        anvil.js.get_dom_node(self.stage).scrollIntoView()
        state.toast("Opened " + row["name"])

    def _update_system(self, row, **event_args):
        if state.call("save_system", row["name"], self.stage.system(), row["id"]):
            state.toast("Updated " + row["name"], "ok")
            self._systems()

    def _delete_system(self, row, **event_args):
        if state.call("delete_system", row["id"]):
            self._systems()

    @handle("stage", "lab_ask")
    def stage_lab_ask(self, name, args, **event_args):
        """The engine asks the server through the page, so sign-in, messages and the spinner work as everywhere else."""
        if name not in self.ASK:
            return
        if name == "save_eval_set" and not args[2] and self.sets["n"] >= self.sets["limit"] and self.sets["limit"] < 4 and not lifetime.gate("More than three test sets", was_free=True):
            self.stage.reply(name, None)
            return
        r = state.call(name, *(args + [ax.today()] if self.ASK[name] else args))
        if r and name == "my_eval_sets":
            self.sets = {"n": len(r["sets"]), "limit": r["limit"]}
        if r and name == "save_eval_set":
            state.toast("Saved", "ok")
        self.stage.reply(name, r)

    @handle("stage", "lab_done")
    def stage_lab_done(self, score, detail, **event_args):
        if self._saved:
            return
        self._saved = True
        self.best_label.visible, self.best_label.text = True, "Completed"
        if not self.signed_in:
            state.toast("Goal reached! Enrol (free) to have your labs recorded.", "ok")
            return
        try:
            d = json.loads(detail or "{}")
        except Exception:
            d = {}
        r = state.call("save_lab_run", self.lab_id, score, d if isinstance(d, dict) else {}, ax.today())
        if r:
            state.toast("Goal reached · +%d XP" % r["xp_gained"], "ok")
            if r["first"]:
                ax.confetti()
