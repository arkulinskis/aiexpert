from anvil import *

from ._anvil_designer import FreshTrackTemplate
from ... import ax


class FreshTrack(FreshTrackTemplate):
    """A program and its modules in the freshness ledger. item = {title, modules}."""

    def __init__(self, **properties):
        super().__init__(**properties)
        ax.set_text(self.dom_nodes["title"], self.item["title"])
        self.rows_panel.items = self.item["modules"]
