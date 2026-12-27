from anvil import *
from anvil.js import window

from ._anvil_designer import ProjectTemplate
from ... import ax, lifetime, state


class Project(ProjectTemplate):
    """#project[/<id>]: one AI feature from idea to evaluated release, stage by stage (Projects.py), then a public write-up if its owner wants one.
    Every stage saves by itself with its version; a stage saved in another window is never overwritten."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.hero.set(fig="architect", title="Your project", lead="Take one idea all the way to a release you can defend, with your own test set, and end with a page you can show.",
                      crumbs=[["#home", "Home"], [None, "Your project"]])
        self.rail_panel.add_event_handler("x-open", self._open)
        self.p: dict = {}
        self.d: dict = {}
        self.stage = ""
        self._load(args[0] if args else None)

    def _load(self, open_id=None):
        d = state.call("my_projects", open_id)
        if not d:
            return
        self.d = d
        self.p = d["project"] or {}
        self.start_part.visible, self.work_part.visible = not self.p, bool(self.p)
        self.other_box.visible = bool(self.p)
        self.items_panel.items = [{"title": i["title"], "sub": "%d of %d stages" % (i["done"], len(d["stages"])), "end": "public" if i["public"] else "", "href": "#project/" + window.encodeURIComponent(i["id"])}
                                  for i in d["items"] if not self.p or i["id"] != self.p["id"]]
        if self.p:
            self.stage = self.p["next"] or "story"
            self._draw()

    def _draw(self):
        p, n = self.p, self.dom_nodes
        ids = [s["id"] for s in self.d["stages"]]
        s = self.d["stages"][ids.index(self.stage)]
        now = p["stages"][self.stage]
        ax.set_text(n["p_title"], p["title"])
        self.rail_panel.items = [{"id": x["id"], "n": i + 1, "title": x["title"], "done": p["stages"][x["id"]]["done"], "on": x["id"] == self.stage} for i, x in enumerate(self.d["stages"])]
        ax.set_text(n["s_title"], s["title"])
        ax.set_text(n["s_lead"], s["lead"])
        ax.set_text(n["s_mod"], s["module"]["title"])
        n["s_mod"].setAttribute("href", "#module/" + s["module"]["id"])
        self.fields_panel.items = [dict(f, value=now["text"].get(f["id"]) or "", sets=self.d["sets"]) for f in s["fields"]]
        num = p.get("numbers")
        self.numbers_label.visible = self.stage == "tests" and bool(num)
        if num:
            self.numbers_label.text = "In your project since %s: %s, %d of %d answers labelled." % (ax.date(num["at"]), num["name"], num["labelled"], num["items"])
        self.save_button.text = "Save" if self.stage == ids[-1] else "Save and go on"
        left = [x["title"] for x in self.d["stages"] if not p["stages"][x["id"]]["done"]]
        self.public_box.visible = bool(p["public"])
        self.publish_button.visible = not p["public"] and not p["closed"] and not left
        self.closed_label.visible = p["closed"]
        ax.set_text(n["pub_text"], "Anyone with the link can read your write-up." if p["public"] else "" if p["closed"] else
                    "All seven stages are written. Publish them as one page, or keep them to yourself." if not left else "Nobody else can see this. You can publish a page when these are done: %s." % ", ".join(left))
        if p["public"]:
            n["pub_link"].setAttribute("href", "#work/" + p["code"])

    def _open(self, stage, **event_args):
        if self._changed() and not confirm("Leave this stage without saving your changes?", buttons=[("Stay", False), ("Leave", True)], role="app-dialog"):
            return
        self.stage = stage
        self._draw()
        self._top()

    def _top(self):
        node = self.dom_nodes["s_title"]
        node.focus()
        node.scrollIntoView()

    def _values(self):
        return {getattr(c, "item")["id"]: getattr(c, "value")() for c in self.fields_panel.get_components()}

    def _changed(self):
        old = self.p["stages"][self.stage]["text"] if self.p else {}
        return any((v or "").strip() != (old.get(k) or "") for k, v in self._values().items())

    @handle("start_button", "click")
    def start_button_click(self, **event_args):
        r = state.call("start_project", self.title_box.text or "")
        if r:
            self._load(r["id"])

    @handle("title_box", "pressed_enter")
    def title_box_enter(self, **event_args):
        self.start_button_click()

    @handle("new_button", "click")
    def new_button_click(self, **event_args):
        if len(self.d["items"]) >= self.d["limit"] and self.d["limit"] < 2 and not lifetime.gate("More than one project", was_free=True):
            return
        self.start_part.visible, self.work_part.visible, self.other_box.visible = True, False, False
        self.title_box.focus()

    @handle("save_button", "click")
    def save_button_click(self, **event_args):
        done = self.p["stages"][self.stage]
        r = state.call("save_project_stage", self.p["id"], self.stage, self._values(), done["rev"], ax.today())
        if not r:
            return
        self.p = r["project"]
        state.toast("Saved" + (" · +%d XP for a release decision" % r["xp"] if r["xp"] else ""), "ok")
        ids = [s["id"] for s in self.d["stages"]]
        i = ids.index(self.stage)
        if self.p["stages"][self.stage]["done"] and i + 1 < len(ids):
            self.stage = ids[i + 1]
            self._draw()
            self._top()
        else:
            self._draw()

    @handle("publish_button", "click")
    def publish_button_click(self, **event_args):
        if self._changed():
            state.toast("Save your changes first.", "error")
            return
        if confirm("Publish this as a page anyone can read? It shows your name (%s) and everything you wrote in the seven stages. You can close it again at any time." % (self.d["name"] or "not set yet"), buttons=[("Not now", False), ("Publish", True)], role="app-dialog"):
            self._publish(True)

    @handle("close_button", "click")
    def close_button_click(self, **event_args):
        self._publish(False)

    def _publish(self, on):
        r = state.call("publish_project", self.p["id"], on)
        if r:
            self.p = r["project"]
            state.toast("Your page is public." if on else "Your page is closed. The link no longer works.", "ok")
            self._draw()

    @handle("copy_button", "click")
    def copy_button_click(self, **event_args):
        window.navigator.clipboard.writeText(str(window.location.href).split("#")[0] + "#work/" + self.p["code"])
        state.toast("Link copied", "ok")

    @handle("delete_button", "click")
    def delete_button_click(self, **event_args):
        if confirm("Delete this project and everything you wrote in it? A public page closes too.", buttons=[("Keep it", False), ("Delete", True)], role="app-dialog"):
            if state.call("delete_project", self.p["id"]):
                self._load()
