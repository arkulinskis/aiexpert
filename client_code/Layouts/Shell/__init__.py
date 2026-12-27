import datetime

from anvil import *
import anvil.js
from anvil.js import window

from ._anvil_designer import ShellTemplate
from ... import auth, lifetime, router, state

THEMES = ["auto", "light", "dark"]
LEGAL_LINE = ("© %d AI Expert. An independent training program. The app itself issues its certificates, the exams are self-assessed, and they "
              "are not accredited academic qualifications or vendor certifications. Incident files are drawn from public "
              "reporting; product names belong to their owners.")


class Shell(ShellTemplate):
    """The frame around every page: the top bar (members: menu + account button; visitors: Programs, Labs, Library,
    Incidents and Sign in / Start free), the account menu, the footer (three columns, the stamp, the legal line) and the phone
    tab bar. Pages use it with <anvil-form layout="AI_Expert.Layouts.Shell">.

    Anvil keeps ONE Shell while pages come and go (open_form only swaps the "content" slot when the layout matches),
    so everything that depends on who is signed in or which page is open is drawn in refresh(), which router.show()
    calls after every page change. Never only in __init__."""

    def __init__(self, **properties):
        super().__init__(**properties)
        self.copyright_label.text = LEGAL_LINE % datetime.date.today().year
        self._outside = anvil.js.report_exceptions(self._close_menu_outside)
        self._keys = anvil.js.report_exceptions(self._key)
        self.refresh("")

    def refresh(self, page):
        me = state.me()
        self.classes.update({"signed-in": bool(me), "signed-out": not me})
        self.member_actions.visible = bool(me)
        self.guest_actions.visible = not me and page != "auth"
        self.tabbar.visible = bool(me)
        self.menu.visible = False
        state.set_attr(self.brand, "href", "#home" if me else "#landing")
        header = (router.NAV + router.NAV_MORE) if me else router.GUEST_NAV
        self.nav_panel.items = [{"page": p, "label": label, "icon": icon, "on": p == page} for p, label, icon in header]
        self.tab_panel.items = [{"page": p, "label": label, "icon": icon, "on": p == page}
                                for p, label, icon in router.NAV] if me else []
        self.tab_profile.classes["on"] = page == "profile"
        self.ft_mine.visible = self.ft_team.visible = bool(me)
        self.ft_how.visible = not me
        if me:
            self.avatar_button.text = state.initials(me.get("name") or me.get("email"))
            self.menu_name.text = me.get("name") or "Add your name in your profile"
            self.menu_email.text = me.get("email") or ""
            self.menu_rank.text = "%s · %d XP" % (me.get("rank"), me.get("xp") or 0) if me.get("rank") else ""
            self.menu_rank.visible = bool(me.get("rank"))
            self.admin_link.visible = bool(me.get("is_admin"))
            self.lifetime_link.visible = lifetime.gate_on() and not lifetime.status().get("early")   # early accounts have it all
        self._show_theme()

    # ---- account menu
    @handle("avatar_button", "click")
    def avatar_button_click(self, **event_args):
        self.menu.visible = not self.menu.visible
        state.set_control_attr(self.avatar_button, "aria-expanded", "true" if self.menu.visible else "false")

    def _close_menu_outside(self, event):
        if self.menu.visible and not event.target.closest(".anvil-role-avatar, .ui-menu .ui-seg"):
            self.menu.visible = False

    def _key(self, event):
        if getattr(event, "key", None) == "Escape":
            self.menu.visible = False

    @handle("", "show")
    def form_show(self, **event_args):
        state.set_control_attr(self.avatar_button, "aria-label", "Your account")
        state.set_control_attr(self.avatar_button, "aria-haspopup", "true")
        window.document.addEventListener("click", self._outside, True)
        window.document.addEventListener("keydown", self._keys)

    @handle("", "hide")
    def form_hide(self, **event_args):
        window.document.removeEventListener("click", self._outside, True)
        window.document.removeEventListener("keydown", self._keys)

    def theme_click(self, event):
        state.set_theme(event.currentTarget.getAttribute("data-theme-set"))
        self._show_theme()

    def _show_theme(self):
        t = state.theme()
        for name, el in zip(THEMES, [self.theme_auto, self.theme_light, self.theme_dark]):
            el.classes["on"] = name == t

    def lifetime_click(self, event):
        self.menu.visible = False
        lifetime.offer()

    def feedback_click(self, event):
        self.menu.visible = False
        state.feedback()

    def sign_out_click(self, event):
        auth.sign_out()
        state.toast("Signed out. See you soon.")
        router.go("landing")
