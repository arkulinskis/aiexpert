from anvil import *

from ._anvil_designer import WorkStageTemplate


class WorkStage(WorkStageTemplate):
    """One stage of a public write-up. item = {title, rows: [{q, a}], numbers (only on the measuring stage)}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        x, n = self.item, self.dom_nodes
        n["title"].textContent = x["title"]
        self.rows_panel.items = x["rows"]
        d = x.get("numbers")
        self.numbers_box.visible = bool(d)
        if d:
            n["n_all"].textContent = str(d["labelled"])
            n["n_good"].textContent = "%d of %d" % (d["good"], d["labelled"])
            j = d["judge"]
            n["n_judge"].textContent = "%d of %d" % (j["tp"] + j["tn"], j["n"])
            n["n_kappa"].textContent = "%.2f" % j["kappa"] if j["kappa"] is not None else "can't be said"
