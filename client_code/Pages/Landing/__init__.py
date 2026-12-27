import anvil.server
from anvil import *
from anvil.js import window

from ._anvil_designer import LandingTemplate
from ... import lifetime, router, state

SAMPLE = {"holder": "Priya Raman", "credential": "Certificate in Production RAG", "code": "AIX-RAG-2026-T4WX9N",
          "track": "rag", "demo": True,
          "modules": ["Chunking and indexing", "Hybrid search", "Query rewriting and reranking", "Measuring retrieval and grounding"]}
SHOWN_CASES = ["replit", "echoleak", "aircanada"]
SHOWN_LABS = ["review", "bench", "cost"]     # next to the broken system, which has its own place


# The app's video on the Addanapp YouTube channel (APP_MAKER/youtube/manifest.json), shown in the Watch section.
YT_VIDEO = "TszPciZviio"
# The step-by-step how-to video (APP_MAKER/youtube/watch_both.py), the second frame in the Watch section.
YT_HOWTO = "yl3Bhk1vunY"


class Landing(LandingTemplate):
    """#landing (Persuade): the front door. The hero is The Line (Components/Line): a working example system that
    visitors can break. Then the demo-vs-production pipeline (Components/Pipeline) with the contrasts as a table, how learning works, the programs (get_catalog),
    one broken system and three labs (get_labs), three incident files, the sample certificate with a credential lookup, the Honour Roll
    (get_honour_roll) and questions. Static copy lives in the template."""

    def __init__(self, args=(), **properties):
        super().__init__(**properties)
        self.dom_nodes["yt_cover"].addEventListener("click", self._play)
        self.dom_nodes["yt_cover_howto"].addEventListener("click", self._play_howto)
        me = state.me()
        self.guest_cta.visible, self.member_cta.visible = not me, bool(me)
        self.band_guest.visible, self.band_member.visible = not me, bool(me)
        self.sample_cert.cert = dict(SAMPLE, issued=str(window.Date().toISOString()))
        state.set_control_attr(self.code_box, "aria-label", "Credential ID")
        cat = state.call("get_catalog")
        if cat:
            self.programs_panel.items = cat["tracks"]
            n = self.dom_nodes
            n["n_modules"].textContent = str(cat["totals"]["modules"])
            n["n_cases"].textContent = str(cat["cases"])
            n["n_items"].textContent = str(cat["totals"]["items"])
        if lifetime.gate_on():
            self.dom_nodes["paid_line"].textContent = "Six more interview rooms and saving many systems, projects and test sets of your own cost $%g once." % float(lifetime.status().get("price") or 0)
        self.labs_panel.items = [x for x in anvil.server.call_s("get_labs")["labs"] if x["id"] in SHOWN_LABS]
        cases = anvil.server.call_s("get_cases")
        self.cases_panel.items = [c for c in cases["cases"] if c["id"] in SHOWN_CASES]
        honour = anvil.server.call_s("get_honour_roll")["items"][:6]
        self.honour_panel.items = honour
        self.no_honour.visible = not honour
        self.honour_panel.visible = bool(honour)

    def _play(self, event):
        """Swap the video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_VIDEO + '?autoplay=1&rel=0&playsinline=1" '
            'title="AI Expert video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')

    def _play_howto(self, event):
        """Swap the how-to video's cover for YouTube's player (privacy-enhanced); nothing loads from YouTube before this click."""
        self.dom_nodes["yt_frame_howto"].innerHTML = (
            '<iframe src="https://www.youtube-nocookie.com/embed/' + YT_HOWTO + '?autoplay=1&rel=0&playsinline=1" '
            'title="AI Expert how-to video" allow="autoplay; encrypted-media; picture-in-picture; fullscreen" allowfullscreen '
            'referrerpolicy="strict-origin-when-cross-origin"></iframe>')
    @handle("code_box", "pressed_enter")
    def code_box_pressed_enter(self, **event_args):
        self.verify_button_click()

    @handle("verify_button", "click")
    def verify_button_click(self, **event_args):
        code = (self.code_box.text or "").strip()
        if code:
            router.go("verify", code.upper())
