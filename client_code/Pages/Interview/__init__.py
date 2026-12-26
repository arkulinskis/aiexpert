import anvil.js
import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import InterviewTemplate
from ... import ax, lifetime, router, state

STEPS = [("ask", "Ask"), ("design", "Design"), ("twist", "Curveball"), ("debrief", "Debrief")]


class Interview(InterviewTemplate):
    """#interview (public list of rooms) and #interview/<id> (one of the member's interviews, Interview.py).
    The server holds the stage and the clock; the page shows what the server sends for that stage. Drafts of the
    design and the reply stay in this browser until they are handed in."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.id = args[0] if args else ""
        self.d: dict = {}
        self._question = ""
        self._timer = None
        self._t0 = 0
        self.rooms_panel.add_event_handler("x-start", self._start)
        self.mine_panel.add_event_handler("x-delete", self._delete)
        for box, limit in ((self.question_box, "300"), (self.design_box, "8000"), (self.reply_box, "4000")):
            state.set_control_attr(box, "maxlength", limit)
        self.list_part.visible, self.room_part.visible, self.missing_part.visible = not self.id, False, False
        if self.id:
            self._open()
        else:
            self._list()

    # ---- the rooms
    def _list(self):
        d = anvil.server.call("get_interviews")
        self.hero.set(fig="ops", title="Interview practice: ask before you design",
                      lead="An interviewer gives you a vague problem. You ask, you design, then something goes wrong. Afterwards you see which decisive question you never asked.",
                      crumbs=[["#tracks", "Programs"], [None, "Interview practice"]],
                      meta=[["clock", "About 30 minutes, the clock never cuts you off"], ["pen", "In writing, rated by yourself"]])
        best, going = {}, set()
        for m in d["mine"]:
            if m["stage"] == "done":
                best[m["room"]] = max(best.get(m["room"], 0), m["score"])
            else:
                going.add(m["room"])
        self.rooms_panel.items = [dict(r, done=best.get(r["id"], 0), resume=r["id"] in going) for r in d["rooms"]]
        self.mine_box.visible = bool(d["mine"])
        self.mine_panel.items = d["mine"]
        self.sample_box.visible = not d["mine"]

    def _start(self, room, **event_args):
        if not state.me():
            router.remember_after("#interview")
            state.toast("Sign in or create a free account to start: your interview is saved as you go.")
            router.go("auth", "signup")
            return
        if not room["open"] and not room.get("resume") and not lifetime.gate("This interview room", was_free=True):
            return
        r = state.call("start_interview", room["id"])
        if r:
            router.go("interview", r["interview"]["id"])

    def _delete(self, ref, **event_args):
        if state.call("delete_interview", ref):
            self._list()

    # ---- one interview
    def _open(self):
        if not state.me():
            self.missing_part.visible = True
            self.hero.set(title="Interview practice", crumbs=[["#interview", "Interview practice"], [None, "Sign in"]])
            return
        r = anvil.server.call("get_interview", self.id)
        if not r.get("ok"):
            self.missing_part.visible = True
            self.hero.set(title="Interview not found", crumbs=[["#interview", "Interview practice"], [None, "Not found"]])
            return
        self.room_part.visible = True
        self._draw(r["interview"])

    def _draw(self, d):
        old = self.d.get("stage")
        self.d = d
        n, stage = self.dom_nodes, d["stage"]
        if old is None:
            ax.title(d["room"]["title"])
            self.hero.set(fig="ops", title=d["room"]["title"], crumbs=[["#interview", "Interview practice"], [None, d["room"]["title"]]])
            ax.set_text(n["opening"], "\u201c%s\u201d" % d["room"]["opening"])
        at = [s for s, _t in STEPS].index("debrief" if stage == "done" else stage)
        marks = [n["s_ask"], n["s_design"], n["s_twist"], n["s_debrief"]]
        for i in range(len(marks)):
            li = marks[i]
            li.className = "on" if i == at else ("was" if i < at else "")
            if i == at:
                li.setAttribute("aria-current", "step")
            else:
                li.removeAttribute("aria-current")
        self.log_panel.items = d["log"]
        self.ask_part.visible, self.design_part.visible = stage == "ask", stage == "design"
        self.twist_part.visible, self.debrief_part.visible = stage == "twist", stage in ("debrief", "done")
        self.pick_part.visible = False
        if stage == "ask":
            left = d["questions_left"]
            ax.set_text(n["left"], state.plural(left, "question") + " left" if left else "No questions left. On to your design.")
            self.ask_button.enabled = self.question_box.enabled = left > 0
        elif stage == "design" and old != stage:
            self.design_box.text = state.store_get("iv-design-" + d["id"], "")
        elif stage == "twist":
            ax.set_text(n["twist"], "\u201c%s\u201d" % d["twist"])
            if old != stage:
                self.reply_box.text = state.store_get("iv-reply-" + d["id"], "")
        elif stage in ("debrief", "done"):
            self._debrief(d)
        self._clock_start(d)
        if old is not None and old != stage:
            n["steps"].scrollIntoView()
            box = {"design": self.design_box, "twist": self.reply_box}.get(stage)
            if box is not None:
                state.focus(box)

    def _debrief(self, d):
        n = self.dom_nodes
        ok = d["asked_well"]
        ax.set_text(n["verdict"], ["You asked none of the four questions that decide this design.",
                                   "You asked one of the four questions that decide this design.", "You asked two of the four questions that decide this design.",
                                   "You asked three of the four questions that decide this design.", "You asked all four questions that decide this design."][ok])
        m = d["minutes"]
        ax.set_text(n["times"], "Your time: %s asking, %s designing, %s on the curveball." % tuple("%g min" % round(m.get(k, 0)) for k in ("ask", "design", "twist")))
        self.crit_panel.items = d["critical"]
        ax.set_text(n["mine_design"], d["design"])
        ax.set_text(n["twist2"], "\u201c%s\u201d" % d["twist"])
        ax.set_text(n["mine_reply"], d["reply"])
        ax.set_text(n["look"], d["look"])
        self.model_panel.items = d["model"]
        done = d["stage"] == "done"
        self.rate_part.visible, self.done_part.visible = not done, done
        if not done:
            self.rubric.items = d["rubric"]
        else:
            ax.set_text(n["score"], "%d%%" % d["score"])
            self.points_panel.items = [{"text": t, "good": bool(p)} for t, p in zip(d["rubric"], d["points"])]

    # ---- the clock (only information, nothing closes)
    def _clock_start(self, d):
        self._clock_stop()
        self.dom_nodes["clock"].hidden = not d["soft_minutes"]
        if d["soft_minutes"]:
            self._t0 = window.Date.now() - 1000 * d["elapsed"]
            self._timer = window.setInterval(anvil.js.report_exceptions(self._tick), 1000)
            self._tick()

    def _clock_stop(self):
        if self._timer is not None:
            window.clearInterval(self._timer)
            self._timer = None

    def _tick(self):
        s = max(0, int((window.Date.now() - self._t0) / 1000))
        soft = self.d["soft_minutes"]
        text = "%d:%02d of about %d min" % (s // 60, s % 60, soft) if s < 3600 else "over an hour of about %d min" % soft
        ax.set_text(self.dom_nodes["clock"], text + (", take the time you need" if s > soft * 60 else ""))

    @handle("", "hide")
    def form_hide(self, **event_args):
        self._clock_stop()

    # ---- asking
    def _ask(self, topic=None):
        q = self._question if topic else (self.question_box.text or "").strip()
        if len(q) < 8:
            state.toast("Write a full question.", "error")
            return
        r = state.call("ask_interviewer", self.id, q, topic) if topic else state.call("ask_interviewer", self.id, q)
        if not r:
            return
        if r["unclear"]:
            self._question = q
            self.pick_part.visible = True
            box = self.dom_nodes["picks"]
            box.innerHTML = ""
            for t in r["topics"]:
                b = window.document.createElement("button")
                b.className, b.textContent = "ui-btn sm", t["name"]
                b.setAttribute("type", "button")
                b.addEventListener("click", anvil.js.report_exceptions(lambda e, i=t["id"]: self._ask(i)))
                box.appendChild(b)
            return
        self.question_box.text = ""
        self._draw(r["interview"])
        state.focus(self.question_box)

    @handle("ask_button", "click")
    def ask_button_click(self, **event_args):
        self._ask()

    @handle("question_box", "pressed_enter")
    def question_box_pressed_enter(self, **event_args):
        self._ask()

    @handle("end_button", "click")
    def end_button_click(self, **event_args):
        r = state.call("end_questions", self.id)
        if r:
            self._draw(r["interview"])

    # ---- writing
    @handle("design_box", "change")
    def design_box_change(self, **event_args):
        state.store_set("iv-design-" + self.id, self.design_box.text or "")

    @handle("reply_box", "change")
    def reply_box_change(self, **event_args):
        state.store_set("iv-reply-" + self.id, self.reply_box.text or "")

    @handle("design_button", "click")
    def design_button_click(self, **event_args):
        r = state.call("submit_design", self.id, self.design_box.text or "")
        if r:
            state.store_set("iv-design-" + self.id, "")
            self._draw(r["interview"])

    @handle("reply_button", "click")
    def reply_button_click(self, **event_args):
        r = state.call("submit_reply", self.id, self.reply_box.text or "")
        if r:
            state.store_set("iv-reply-" + self.id, "")
            self._draw(r["interview"])

    @handle("rate_button", "click")
    def rate_button_click(self, **event_args):
        r = state.call("rate_interview", self.id, self.rubric.value(), ax.today())
        if r:
            self._draw(r["interview"])
            state.toast("Interview saved · +%d XP" % r["xp_gained"], "ok")
