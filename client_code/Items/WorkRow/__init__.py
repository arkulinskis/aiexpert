from anvil import *

from ._anvil_designer import WorkRowTemplate


class WorkRow(WorkRowTemplate):
    """A question and its answer in a public write-up. item = {q, a}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.dom_nodes["q"].textContent = self.item["q"]
        self.dom_nodes["a"].textContent = self.item["a"]
