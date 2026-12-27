from anvil import *

from ._anvil_designer import ProjectFieldTemplate
from ... import state


class ProjectField(ProjectFieldTemplate):
    """One question of a project stage. item = {id, q, type (long, short, choice, set), options, hint, needed, value, sets}. value() reads it."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x = self.item
        self.dom_nodes["q"].textContent = x["q"]
        self.dom_nodes["opt"].hidden = bool(x["needed"])
        kind = x["type"]
        self.long_box.visible, self.short_box.visible, self.pick_box.visible = kind == "long", kind == "short", kind in ("choice", "set")
        self.set_box.visible = kind == "set"
        if kind in ("long", "short"):
            box = self.long_box if kind == "long" else self.short_box
            box.text = x.get("value") or ""
            box.placeholder = ("For example: " + x["hint"]) if x["hint"] and not x["hint"].startswith("https") else x["hint"]
            state.set_control_attr(box, "maxlength", 1500 if kind == "long" else 120)
        elif kind == "choice":
            box = self.pick_box
            box.items = [("Choose", "")] + [(o, o) for o in x["options"]]
            box.selected_value = x.get("value") or ""
        else:
            box = self.pick_box
            ids = [s["id"] for s in x["sets"]]
            box.items = [("Choose a test set" if ids else "No test set saved yet", "")] + [("%s (%d answers)" % (s["name"], s["items"]), s["id"]) for s in x["sets"]]
            box.selected_value = x.get("value") if x.get("value") in ids else ""
        state.set_control_attr(box, "aria-label", x["q"])

    def value(self):
        kind = self.item["type"]
        return (self.long_box.text if kind == "long" else self.short_box.text if kind == "short" else self.pick_box.selected_value) or ""
