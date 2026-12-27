import json

import anvil.js
from anvil import *
from anvil.js import window

from ._anvil_designer import TeamTemplate
from ... import ax, router, state


class Team(TeamTemplate):
    """#team: strengths and gaps by topic for people who agreed (Team.py). A manager sees the people in their team; everybody sees their own
    report, which is exactly what their manager gets. #team/join/<code>: the invitation. #team/paid/<session>: back from Stripe."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.hero.set(fig="evals", title="Your team", lead="See what a team knows and what to learn next, topic by topic. Only for people who agree, and they see exactly what you see.",
                      crumbs=[["#home", "Home"], [None, "Your team"]])
        self.person: dict = {}
        self._pick = anvil.js.report_exceptions(self._show_person)
        self.invite_part.visible = self.team_part.visible = False
        self.code = args[1] if len(args) > 1 and args[0] == "join" else ""
        if len(args) > 1 and args[0] == "paid":
            if state.call("team_confirm", args[1]):
                state.toast("Thank you! The team pack is on.", "ok")
            router.replace("team")
        if self.code:
            self._invite()
        else:
            self._load()

    # ---- an invitation
    def _invite(self):
        r = state.call("team_invite", self.code)
        if not r:
            self.code = ""
            self._load()
            return
        self.invite_part.visible = True
        n = self.dom_nodes
        ax.set_text(n["i_title"], "%s invites you to %s" % (r["manager"], r["team"]))
        ax.set_text(n["i_name"], "They will see this, under the name “%s”:" % r["name"])
        self.i_panel.items = r["mine"]
        problem = ("This is your own team. Send this page's address to the people in it." if r["own"] else "You are in this team already." if r["already"] else
                   "You are in another team. Leave it first, then open this link again." if r["other"] else "This team is full. Its manager can make room." if r["full"] else "")
        self.i_problem.visible, self.i_problem.text = bool(problem), problem
        self.agree_box.visible = self.join_button.visible = not problem

    @handle("join_button", "click")
    def join_button_click(self, **event_args):
        if state.call("join_team", self.code, bool(self.agree_box.checked)):
            state.toast("You joined the team", "ok")
            router.go("team")

    # ---- my team
    def _load(self):
        d = state.call("my_team")
        if not d:
            return
        self.d = d
        self.invite_part.visible, self.team_part.visible = False, True
        m, j, n = d["managed"], d["joined"], self.dom_nodes
        self.make_box.visible, self.managed_box.visible = not m, bool(m)
        self.joined_box.visible = bool(j)
        n["mine_part"].style.order = "-1" if j and not m else ""     # in somebody's team: first what is shared, then a team of one's own
        self.mine_panel.items = d["mine"]
        ax.set_text(n["mine_h"], "What %s sees about you" % j["manager"] if j else "Your own report")
        ax.set_text(n["mine_p"], "In %s since %s. This is all of it: no answers, no dates, no email address." % (j["name"], ax.date(j["since"], "long")) if j else
                    "Nobody else sees this. If you join a team, its manager sees exactly this list and your name.")
        if m:
            self._managed(m)

    def _managed(self, m):
        n = self.dom_nodes
        ax.set_text(n["t_name"], m["name"])
        ax.set_text(n["t_seats"], "%d of %d places taken" % (len(m["people"]), m["seats"]))
        ax.set_text(n["t_link"], self._link())
        self.person = {}
        self.person_box.visible = False
        self.none_label.visible = not m["people"]
        self.table_box.visible = bool(m["people"])
        window.AX.skills(n["table"], json.dumps(m["people"]), self._pick)
        av = m["averages"]
        self.avg_panel.items = sorted(av, key=lambda t: t["pct"]) if av else []
        ax.set_text(n["avg_p"], "Lowest first. An average over %d people." % len(m["people"]) if av else
                    "Averages appear when %d people are in the team. A smaller group would just be somebody's result under another name." % self.d["group"])
        pack = self.d["pack"]
        full = len(m["people"]) >= m["seats"]
        self.pack_box.visible = not m["paid"] and pack["on"]
        ax.set_text(n["pack_text"], "%d people are free. The team pack is $%d once, for this team, with up to %d people." % (self.d["free"], pack["price"], pack["seats"]))
        self.full_label.visible = full and not m["paid"] and not pack["on"]

    def _link(self):
        return str(window.location.href).split("#")[0] + "#team/join/" + self.d["managed"]["code"]

    def _show_person(self, pid):
        p = next((x for x in self.d["managed"]["people"] if x["id"] == str(pid)), None)
        if p is None:
            return
        self.person = p
        self.person_box.visible = True
        ax.set_text(self.dom_nodes["p_name"], p["name"])
        self.p_panel.items = p["topics"]
        self.dom_nodes["p_name"].focus()

    @handle("create_button", "click")
    def create_button_click(self, **event_args):
        if state.call("create_team", self.name_box.text or ""):
            self._load()

    @handle("name_box", "pressed_enter")
    def name_box_enter(self, **event_args):
        self.create_button_click()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        window.navigator.clipboard.writeText(self._link())
        state.toast("Invitation link copied", "ok")

    @handle("renew_button", "click")
    def renew_button_click(self, **event_args):
        if confirm("Make a new link? The old one stops working. People already in the team stay.", buttons=[("Cancel", False), ("Make a new link", True)], role="app-dialog"):
            if state.call("renew_team_link"):
                self._load()

    @handle("remove_button", "click")
    def remove_button_click(self, **event_args):
        if confirm("Take %s out of the team? You will no longer see their report." % self.person["name"], buttons=[("Cancel", False), ("Take out", True)], role="app-dialog"):
            if state.call("remove_from_team", self.person["id"]):
                self._load()

    @handle("end_button", "click")
    def end_button_click(self, **event_args):
        if confirm("Close the team? Everybody leaves it and nothing is shared any more.", buttons=[("Cancel", False), ("Close the team", True)], role="app-dialog"):
            r = state.call("close_team")
            if r:
                state.toast("Everybody has left. Your team pack stays with the team." if r["kept"] else "Team closed", "ok")
                self._load()

    @handle("leave_button", "click")
    def leave_button_click(self, **event_args):
        if confirm("Leave %s? Its manager stops seeing your report at once." % self.d["joined"]["name"], buttons=[("Stay", False), ("Leave", True)], role="app-dialog"):
            if state.call("leave_team"):
                state.toast("You left the team. Nothing is shared any more.", "ok")
                self._load()

    @handle("pack_button", "click")
    def pack_button_click(self, **event_args):
        r = state.call("team_checkout")
        if r:
            window.location.href = r["url"]
