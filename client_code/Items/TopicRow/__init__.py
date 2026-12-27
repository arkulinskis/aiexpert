from anvil import *

from ._anvil_designer import TopicRowTemplate


class TopicRow(TopicRowTemplate):
    """One topic of a skills report. item = {title, level, pct, learned, done, of, solved, exercises} from Team.report, or an average with "gaps"."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["title"].textContent = x["title"]
        n["level"].textContent = x["level"]
        n["level"].className = "lv lv-" + x["level"].split(" ")[0].lower()
        n["bar"].style.width = "%d%%" % x["pct"]
        if "gaps" in x:
            n["sub"].textContent = "%d%% on average" % x["pct"] + (", %d below 40%%" % x["gaps"] if x["gaps"] else "")
        else:
            parts = ["%d%% of drills" % x["learned"], "%d of %d modules" % (x["done"], x["of"])]
            if x["exercises"]:
                parts.append("%d of %d exercise%s" % (x["solved"], x["exercises"], "" if x["exercises"] == 1 else "s"))
            n["sub"].textContent = ", ".join(parts)
