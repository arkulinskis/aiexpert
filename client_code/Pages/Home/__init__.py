from anvil import *
from anvil.js import window

from ._anvil_designer import HomeTemplate
from ... import ax, state


def _greeting():
    h = window.Date().getHours()
    return "Good morning" if h < 12 else "Good afternoon" if h < 18 else "Good evening"


class Home(HomeTemplate):
    """#home (Operate): the member's dashboard from get_dashboard. One next step first (_lead), then the programs as towers
    (Components/Stack, the member's own progress) with the same facts as a list, this week's plan or an invitation to
    make one, the incident of the month (with a real incident file for today), credentials and who was certified lately."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        d = state.call("get_dashboard", ax.today())
        if d:
            self._draw(d)

    def _draw(self, d):
        me, n = d["me"], self.dom_nodes
        r = me["rank"]
        first = ((state.me() or {}).get("name") or "").split(" ")[0]
        ax.set_text(n["greeting"], "%s, %s" % (_greeting(), first) if first else _greeting())
        bits = [me["title"]] if me.get("title") else []
        bits += ["%d of %d drills learned" % (d["learned"], d["total_items"]),
                 "%d of %d modules complete" % (d["modules_done"], d["modules_total"]),
                 state.plural(len(d["credentials"]), "credential")]
        ax.set_text(n["sub"], " · ".join(bits))
        ax.set_text(n["rank"], r["rank"])
        ax.set_text(n["xp"], "%d XP" % me["xp"])
        into = 100 if not r["next_at"] else int(round(100.0 * (me["xp"] - r["floor"]) / (r["next_at"] - r["floor"])))
        self.rank_bar.pct = into
        ax.set_text(n["next_rank"], "%d XP to %s" % (r["next_at"] - me["xp"], r["next"]) if r["next"] else "The highest rank")
        ax.set_text(n["streak"], state.plural(me["streak"], "day"))
        self.week_panel.items = d["week"]
        self._plan(d.get("plan"))
        tracks = {t["id"]: t for t in d["tracks"]}
        self.exams_panel.items = [tracks[i] for i in d["ready_exam"] if i in tracks]
        self.exams_panel.visible = bool(d["ready_exam"])
        self._lead(d)
        self.stack.tracks = [{"id": t["id"], "code": t["code"], "title": t["title"], "mods": t["mods"], "cert": t["status"]["certified"]}
                             for t in d["tracks"]]
        ax.set_text(n["map_text"], "Each tower is a program and each plate a module. Solid plates are complete, pale ones are started, a flag is a certificate."
                    if d["modules_done"] or any(p for t in d["tracks"] for p in t["mods"])
                    else "Nine programs, still empty. Each plate is a module and turns solid when you complete it.")
        self.tracks_panel.items = d["tracks"]
        self.creds_panel.items = d["credentials"]
        self.no_creds.visible = not d["credentials"]
        self.creds_panel.visible = bool(d["credentials"])
        c, m = d["case"], d["month"]
        ax.set_text(n["case_where"], "%s, an invented company · %s" % (m["company"], m["month"]))
        ax.set_text(n["case_title"], m["title"])
        ax.set_text(n["case_summary"], m["story"])
        n["mo_done"].hidden = m["score"] is None
        ax.set_text(n["mo_done"], "" if m["score"] is None else "%d of 3 right" % round(m["score"] * 3 / 100.0))
        n["case_link"].setAttribute("href", "#month")
        n["day_link"].setAttribute("href", "#cases/" + c["id"])
        ax.set_text(n["day_link"], "%s, %s" % (c["title"], c["company"]))
        self.honour_panel.items = [dict(h, compact=True) for h in d["honour"]]
        self.no_honour.visible = not d["honour"]
        self.honour_panel.visible = bool(d["honour"])

    def _lead(self, d):
        """One next step: what is due today, else an open exam, else the next module."""
        n, due, nx = self.dom_nodes, d["due"], d.get("next")
        exam = next((t for t in d["tracks"] if t["id"] in d["ready_exam"]), None)
        self.lead_steps.visible = False
        self.review_link.visible = bool(due)
        ax.set_text(n["due"], "%s due for review" % state.plural(due, "drill"))
        if due >= 10 or (due and not nx):
            title, text, href, go = "%d drills are due" % due, "A few minutes of recall now keeps them for months.", "#study/review", "Start review"
            self.review_link.visible = False
        elif exam:
            title, text, href, go = "Your exam is open: %s" % exam["title"], "Every module is complete. Allow about 30 minutes in one sitting.", "#exam/" + exam["id"], "Go to the exam"
        elif nx:
            st = nx["status"]
            title, text, href, go = nx["title"], "%s, module %d. %s" % (nx["track"], nx["n"], nx["summary"]), "#module/" + nx["id"], "Continue" if st["pct"] else "Begin"
            self.lead_steps.visible = True
            self._step(n["st_read"], st["read"], "Briefing")
            self._step(n["st_drill"], st["learned"] == st["total"], "Drills %d/%d" % (st["learned"], st["total"]))
            self._step(n["st_ch"], st["challenge_passed"], "Challenge")
        else:
            title, text, href, go = "Every program you started is complete", "Choose the next one and keep building toward AI Architect.", "#tracks", "Browse programs"
        ax.set_text(n["lead_title"], title)
        ax.set_text(n["lead_text"], text)
        ax.set_text(n["lead_go"], go)
        n["lead_go"].setAttribute("href", href)

    def _plan(self, p):
        self.plan_card.visible, self.noplan_card.visible = bool(p), not p
        if not p:
            return
        w = p.get("week")
        if w:
            meta = "Week %d of %d · %s" % (w["n"], p["total_weeks"], p["goal_label"])
            if p.get("behind"):
                meta += " · %s behind" % state.plural(p["behind"], "week")
            self.plan_panel.items = w["steps"]
        else:
            meta = "Every step done. Time to aim for the next credential."
            self.plan_panel.items = []
        ax.set_text(self.dom_nodes["plan_meta"], meta)

    def _step(self, node, ok, label):
        node.className = "ui-badge good" if ok else "ui-badge"
        node.innerHTML = '<i class="ic ic-%s"></i>' % ("check" if ok else "clock")
        node.appendChild(window.document.createTextNode(label))
