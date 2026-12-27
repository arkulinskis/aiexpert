"""Your project (#project): one AI feature from idea to evaluated release, ending in a write-up its owner may publish (#work/<code>).

projects.data = {stage id: {"text": {field: ...}, "rev": n, "at": ISO}}. Each stage saves by itself with its own version number, so two
windows on two stages never overwrite each other, and an older copy of the same stage is refused instead of saved.
Public only by the owner's choice: publish_project() makes the address, unpublish closes it at once. The public page shows the typed name
and the written stages, never an email address, and says who wrote it and that nobody here checked it. Numbers from the workbench are
worked out on the server from the test set the owner linked (Bench.summary), and marked as such.
FREE_KEEP project is free; lifetime access and accounts from before payments keep up to KEEP.
"""
import re
import secrets

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Bench
from . import Learning as L
from . import Lifetime

FREE_KEEP, KEEP, LONG = 1, 10, 1500
XP_RELEASE = 40
# id, title, what it is for, module to read, [(field, question, "long"|"short"|"choice"|"set", options or placeholder, must be filled)]
STAGES: list = [
    ("idea", "Idea", "One job, for people you can name.", "prd-ux", [
        ("problem", "What goes wrong today, and for whom?", "long", "Volunteers at the library answer the same 30 questions every Saturday.", True),
        ("better", "How will you notice that it got better?", "long", "Fewer than 10 of those questions reach a volunteer.", True)]),
    ("scope", "Scope", "What it does, and what it leaves alone.", "sec-trifecta", [
        ("does", "What will the first version do?", "long", "Answers questions about opening hours, cards and fines from our own pages.", True),
        ("never", "What must it never do?", "long", "Change an account, or guess a fine.", True),
        ("worst", "What is the worst mistake, and who would notice?", "long", "", True)]),
    ("design", "Design", "The parts, and why each one is there.", "core-tools", [
        ("parts", "Which parts does it have, from question to answer?", "long", "Search over 40 pages, a small model, a check that a source is named.", True),
        ("simpler", "Which simpler way did you try or rule out, and why?", "long", "", True),
        ("data", "Which data does it see, and where does it go?", "long", "", True)]),
    ("tests", "Test set", "Questions and answers you labelled yourself.", "evl-sets", [
        ("set", "Your test set from the workbench", "set", "", True),
        ("bar", "What result is good enough to release? Write it down before you measure.", "long", "At least 27 of 30 right, and no invented fine at all.", True)]),
    ("measure", "Build and measure", "What you built, and what the numbers say.", "evl-errors", [
        ("built", "What have you built so far?", "long", "", True),
        ("result", "What came out of the test, compared with your bar?", "long", "", True),
        ("changed", "What did you change because of it?", "long", "", False)]),
    ("release", "Release decision", "Yes, no or a little, with reasons.", "ops-reliability", [
        ("decision", "Your decision", "choice", ["Release to everyone", "Release to a few people first", "Don't release yet"], True),
        ("why", "Why? Name the number or the case that decided it.", "long", "", True),
        ("watch", "What will you watch, and when would you switch it off?", "long", "", True)]),
    ("story", "Write-up", "The page other people read.", "evl-observe", [
        ("title", "Title", "short", "A library assistant that knows when to stop", True),
        ("summary", "The project in three sentences", "long", "", True),
        ("learned", "What would you do differently?", "long", "", True),
        ("link", "Link to code or a demo, starting with https", "short", "https://", False)]),
]
STAGE = {s[0]: s for s in STAGES}
NEEDED = [s[0] for s in STAGES]
EMAIL = re.compile(r"[^\s@<>\"']+@[^\s@<>\"']+\.[a-z]{2,}", re.I)


# ------------------------------------------------------------------------------------------- the finished example (invented, always there)
DEMO_CODE = "sample-library-desk"
DEMO: dict = {"author": "Tomás Herrera", "day": "2026-07-04", "text": {
    "idea": {"problem": "On Saturdays two volunteers answer the same thirty questions: opening hours, lost cards, fines. People with real problems wait behind them.",
             "better": "Fewer than ten of those questions reach a volunteer on a normal Saturday, counted by hand for four weeks."},
    "scope": {"does": "Answers questions about opening hours, cards, rooms and how fines work, from the library's own 40 pages, with a link to the page.",
              "never": "Look into an account, name the amount of someone's fine, or promise that a fine is dropped.",
              "worst": "It tells someone there is no fine when there is one. The person notices at the desk, in front of a queue."},
    "design": {"parts": "Search over 40 pages, the three best go to a small model, and a check in code that the answer names one of them. If not: “Please ask at the desk”.",
               "simpler": "A page with the thirty answers. We made it first. It halved the questions and is still the fallback.",
               "data": "The question only. No names, no card numbers: a filter takes long numbers out before the text is sent. Questions are kept for 30 days."},
    "tests": {"set": "sample", "bar": "At least 27 of 30 right, and not one invented fine. Written down on 2 June, before the first run."},
    "measure": {"built": "A box on the library's own page, tested by six volunteers for two weeks.",
                "result": "First run: 24 of 30, and one invented fine. Third run: 28 of 30, and none.",
                "changed": "The price list of 2024 was still in the search. Out it went. Questions about a person's own fine now go straight to the desk."},
    "release": {"decision": "Release to a few people first", "why": "28 of 30 is above the bar, but the one invented fine in the first run is the case that hurts. Two quiet weekdays first.",
                "watch": "Every answer with the word “fine”, read by a person each evening. One wrong amount and the box is switched off the same day."},
    "story": {"title": "A library assistant that knows when to stop",
              "summary": "We built a small assistant that answers the thirty questions our desk hears most. It reads our own pages and sends everything personal to a human. The hardest part was not the model but an old price list.",
              "learned": "Clean the pages before building anything. And ask the volunteers for the questions, not the project group.", "link": ""}}}
DEMO_NUMBERS: dict = {"items": 30, "labelled": 30, "good": 28, "judge": Bench.rates(2, 26, 2, 0), "name": "Saturday questions", "at": "2026-06-20"}


def _stages_public():
    from . import Curriculum as K
    return [{"id": s[0], "title": s[1], "lead": s[2], "module": {"id": s[3], "title": K.MODULES[s[3]]["title"]},
             "fields": [{"id": f[0], "q": f[1], "type": f[2], "options": f[3] if f[2] == "choice" else [], "hint": f[3] if f[2] != "choice" else "", "needed": f[4]} for f in s[4]]} for s in STAGES]


def _done(stage, d):
    text = (d.get(stage) or {}).get("text") or {}
    return all(text.get(f[0]) for f in STAGE[stage][4] if f[4])


def _next(d):
    return next((s for s in NEEDED if not _done(s, d)), None)


def _title(r):
    return ((((r["data"] or {}).get("story") or {}).get("text") or {}).get("title")) or r["title"]


def _full(r):
    d = r["data"] or {}
    return {"id": r.get_id(), "title": r["title"], "stages": {s: {"text": (d.get(s) or {}).get("text") or {}, "rev": int((d.get(s) or {}).get("rev") or 0), "done": _done(s, d)} for s in NEEDED},
            "next": _next(d), "numbers": d.get("numbers"), "public": bool(r["public"]), "code": r["code"] or "", "closed": bool(d.get("closed")), "published": C.iso(r["published"])}


def _own(me, row_id):
    r = C.row_by_id(app_tables.projects, row_id)
    return r if r is not None and r["user"] == me else None


@anvil.server.callable(require_user=True)
def my_projects(open_id=None):
    me = C.require_user()
    rows = list(app_tables.projects.search(tables.order_by("updated", ascending=False), user=me))
    cur = next((r for r in rows if r.get_id() == open_id), rows[0] if rows else None)
    return C.ok(stages=_stages_public(), limit=KEEP if Lifetime.unlocked(me, was_free=True) else FREE_KEEP, most=KEEP, name=C.typed_name(me),
                items=[{"id": r.get_id(), "title": _title(r), "public": bool(r["public"]), "done": sum(_done(s, r["data"] or {}) for s in NEEDED)} for r in rows],
                project=_full(cur) if cur is not None else None,
                sets=[{"id": r.get_id(), "name": r["name"], "items": len((r["data"] or {}).get("items") or [])} for r in app_tables.eval_sets.search(user=me)])


@anvil.server.callable(require_user=True)
def start_project(title):
    me = C.require_user()
    title = C.text(title, 80)
    if len(title) < 3:
        return C.fail("Give your project a working title.")
    return _start(title, Lifetime.unlocked(me, was_free=True))


@tables.in_transaction
def _start(title, full):
    me = C.lock(C.require_user())
    if len(app_tables.projects.search(user=me)) >= (KEEP if full else FREE_KEEP):
        return C.fail("You have %d projects. Delete one first." % KEEP if full else "One project is free. Finish or delete it, or keep up to %d with lifetime access." % KEEP)
    r = app_tables.projects.add_row(user=me, title=title, data={}, public=False, code=None, published=None, created=C.now(), updated=C.now(), is_demo=False)
    return C.ok(id=r.get_id())


def _clean_stage(me, stage, fields):
    """({field: text}, error) with every length capped and every choice, set and link checked."""
    fields = fields if isinstance(fields, dict) else {}
    out = {}
    for fid, _q, kind, options, _needed in STAGE[stage][4]:
        v = C.text(fields.get(fid), 120 if kind == "short" else LONG, multiline=kind == "long")
        if kind == "choice" and v and v not in options:
            return None, "Choose one of the decisions."
        if kind == "set" and v and Bench.own(me, v) is None:
            return None, "That test set isn't yours or was deleted."
        if fid == "link":
            v = "" if v == "https://" else v
            if v and not re.fullmatch(r"https://[\w.-]+\.[a-z]{2,}(:\d+)?(/[^\s\"'<>]*)?", v, re.I):
                return None, "The link must start with https:// and contain no spaces."
        out[fid] = v
    return out, None


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_project_stage(row_id, stage, fields, rev, client_day=None):
    me = C.lock(C.require_user())
    r = _own(me, row_id)
    if r is None:
        return C.fail("That project isn't yours or was deleted.")
    if not isinstance(stage, str) or stage not in STAGE:
        return C.fail("That stage doesn't exist.")
    d = dict(r["data"] or {})
    old = d.get(stage) or {}
    if int(old.get("rev") or 0) != int(C.number(rev, 0, 0, 10 ** 9)):
        return dict(C.fail("This stage was saved in another window. Copy your text, then load the newer version."), conflict=True)
    text, err = _clean_stage(me, stage, fields)
    if text is None:
        return C.fail(err)
    if r["public"] and _email_in(text):
        return C.fail("Your write-up is public, so please take the email address out.")
    d[stage] = {"text": text, "rev": int(old.get("rev") or 0) + 1, "at": C.iso(C.now())}
    if stage == "tests":
        s = Bench.own(me, text["set"]) if text["set"] else None
        d["numbers"] = dict(Bench.summary(s["data"]), name=s["name"], at=C.iso(C.now())) if s is not None else None
    if r["public"] and not _done(stage, d):
        return C.fail("Your write-up is public. Keep the needed answers filled in, or close the page first.")
    gained = 0
    if stage == "release" and _done(stage, d) and not d.get("xp"):
        d["xp"], gained = True, XP_RELEASE
        L.add_xp(me, gained, L.today(client_day))
    r.update(data=d, updated=C.now())
    return C.ok(project=_full(r), xp=gained)


def _email_in(value):
    return any(EMAIL.search(str(v)) for v in value.values())


@anvil.server.callable(require_user=True)
@tables.in_transaction
def publish_project(row_id, on):
    """Open or close the public page. The code stays the same, so a link works again after opening it a second time."""
    me = C.lock(C.require_user())
    r = _own(me, row_id)
    if r is None:
        return C.fail("That project isn't yours or was deleted.")
    d = r["data"] or {}
    if on is not True:
        r.update(public=False, updated=C.now())
        return C.ok(project=_full(r))
    if d.get("closed"):
        return C.fail("An administrator closed this page. Write to us with “Submit feedback” if you think that was a mistake.")
    left = _next(d)
    if left:
        return C.fail("Finish “%s” first. The page shows every stage." % STAGE[left][1])
    if not C.typed_name(me):
        return C.fail("Add your name in your profile first. It is shown as the author.")
    if EMAIL.search(C.typed_name(me)) or any(_email_in((d.get(s) or {}).get("text") or {}) for s in NEEDED):
        return C.fail("There is an email address in your text. Please take it out before you publish.")
    r.update(public=True, code=r["code"] or secrets.token_hex(8), published=r["published"] or C.now(), updated=C.now())
    return C.ok(project=_full(r))


@anvil.server.callable(require_user=True)
def delete_project(row_id):
    r = _own(C.require_user(), row_id)
    if r is None:
        return C.fail("That project isn't yours or was deleted.")
    r.delete()
    return C.ok()


def _rows(texts):
    return [{"id": s[0], "title": s[1], "rows": [{"q": f[1], "a": (texts.get(s[0]) or {}).get(f[0]) or ""} for f in s[4]
                                                   if f[0] not in ("title", "link", "set") and (texts.get(s[0]) or {}).get(f[0])]} for s in STAGES]


@anvil.server.callable
def get_work(code):
    """The public write-up. Only what its owner published."""
    if code == DEMO_CODE:
        return C.ok(title=DEMO["text"]["story"]["title"], author=DEMO["author"], published=DEMO["day"], updated=DEMO["day"], sample=True, link="",
                    numbers=DEMO_NUMBERS, mine=False, stages=_rows(DEMO["text"]))
    r = app_tables.projects.get(code=code, public=True) if isinstance(code, str) and re.fullmatch(r"[0-9a-f]{16}", code) else None
    who = C.live_user(r["user"]) if r is not None else None
    if r is None or who is None:
        return C.fail("This page isn't public.")
    d = r["data"] or {}
    texts = {s: (d.get(s) or {}).get("text") or {} for s in NEEDED}
    return C.ok(title=_title(r), author=C.typed_name(who) or C.NO_NAME, published=C.iso(r["published"]), updated=C.iso(r["updated"]), sample=False,
                link=texts["story"].get("link") or "", numbers=d.get("numbers"), mine=C.me() == who, stages=_rows(texts))


# ------------------------------------------------------------------------------------------- admin
@anvil.server.callable(require_user=True)
def admin_projects():
    C.require_admin()
    rows = [r for r in app_tables.projects.search(tables.order_by("updated", ascending=False)) if r["public"] or (r["data"] or {}).get("closed")]
    return {"items": [{"id": r.get_id(), "title": _title(r), "who": C.name_of(C.live_user(r["user"])), "code": r["code"] or "", "public": bool(r["public"]),
                       "closed": bool((r["data"] or {}).get("closed"))} for r in rows[:200]]}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def admin_close_project(row_id, closed):
    """Take a public write-up down (or allow it again). The owner keeps the project."""
    C.require_admin()
    r = C.row_by_id(app_tables.projects, row_id)
    if r is None:
        return C.fail("That project was deleted.")
    r.update(data=dict(r["data"] or {}, closed=bool(closed)), public=False if closed else r["public"])
    return C.ok()
