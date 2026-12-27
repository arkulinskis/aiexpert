import anvil.js
from anvil import *
from anvil.js import window

from ._anvil_designer import ChoiceTemplate


class Choice(ChoiceTemplate):
    """A question with one answer to pick. item = {i, q, options, picked (index or None), right (index, once checked)}.
    The pick is kept in item["picked"], so the page reads it from the list it gave."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["q"].textContent = x["q"]
        right, picked = x.get("right"), x.get("picked")
        self._fn = anvil.js.report_exceptions(self._pick)
        for k, text in enumerate(x["options"]):
            label = window.document.createElement("label")
            box = window.document.createElement("input")
            attrs = {"type": "radio", "name": "%s-%s" % (x.get("group") or "ch", x["i"]), "value": str(k)}
            if k == picked:
                attrs["checked"] = "checked"
            if right is not None:
                attrs["disabled"] = "disabled"
            for name, value in attrs.items():
                box.setAttribute(name, value)
            box.addEventListener("change", self._fn)
            label.appendChild(box)
            span = window.document.createElement("span")
            span.textContent = text
            label.appendChild(span)
            if right is not None and (k == right or k == picked):
                label.className = "ok" if k == right else "no"
                note = window.document.createElement("b")
                note.textContent = ("Right, your answer" if picked == right else "The right answer") if k == right else "Your answer"
                label.appendChild(note)
            n["opts"].appendChild(label)

    def _pick(self, event):
        self.item["picked"] = int(event.target.value)
