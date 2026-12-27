"""The curriculum: programs (tracks) -> modules -> drill items (cards + advice calls) and challenges.

Content lives in content_core.py (LLM Foundations) and content_<program>.py, the incident files in content_cases.py
and the Library in content_library.py. content_practice.py adds worked examples and extra recall cards to the first
28 modules (the two programs added 2026-11-28, content_data.py and content_product.py, carry theirs inline).
This module assembles it into lookups and serves the public catalogue pages (no sign-in needed to browse).

Ids: track "rag"; module "rag-hybrid"; drill item "rag-hybrid:c3" (recall card) / "rag-hybrid:a1" ("Demo or production?"
call, kind "advice" internally); challenge "ch-rag-hybrid"; capstone "cap-rag".
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import content_core, content_context, content_rag, content_agents, content_evals, content_security, content_ops
from . import content_data, content_product
from .content_practice import WORKED, MORE_CARDS
from . import content_library as LIB
from . import content_freshness as FR
from .content_cases import CASES, CASE_BY_ID

PASS_CHALLENGE = 70        # % of the rubric to pass a module challenge or the exam scenario
PASS_EXAM_DRILL = 80       # % "Got it" in the exam's recall round
EXAM_ITEMS = 12            # recall items in a final examination

FELLOW_NEED = 3       # specialist certificates needed (plus LLM Foundations) for the AI Architect credential
FELLOW = {"id": "fellow", "code": "ARC", "order": 99, "title": "AI Architect",
          "credential": "AI Expert Certified AI Architect", "fig": "architect",
          "blurb": "Awarded automatically to holders of LLM Foundations and any three specialist certificates."}

TRACKS = []          # ordered list of track dicts (with "modules": [ids], "capstone": {...})
TRACK_BY_ID = {}
MODULES = {}         # id -> module dict (+ "track", "n")
ITEMS = {}           # drill item id -> {"id","kind","module","track", ...}
CHALLENGES = {}      # challenge id -> challenge dict (+ "module" or "capstone_of")


def _add_track(track, modules, capstone):
    t = dict(track)
    t["modules"] = [m["id"] for m in modules]
    t["capstone"] = dict(capstone, capstone_of=t["id"])
    TRACKS.append(t)
    TRACK_BY_ID[t["id"]] = t
    CHALLENGES[t["capstone"]["id"]] = t["capstone"]
    for n, m in enumerate(modules, 1):
        m: dict = dict(m, track=t["id"], n=n)
        # worked examples and extra cards for the first 28 modules live in content_practice.py (new cards append: c7, c8)
        if m["id"] in WORKED and not m.get("example"):
            m["example"] = WORKED[m["id"]]
        if m["id"] in MORE_CARDS:
            m["cards"] = list(m["cards"]) + list(MORE_CARDS[m["id"]])
        MODULES[m["id"]] = m
        for i, (q, a, note) in enumerate(m["cards"], 1):
            ITEMS["%s:c%d" % (m["id"], i)] = {"id": "%s:c%d" % (m["id"], i), "kind": "card", "module": m["id"], "track": t["id"],
                                             "q": q, "a": a, "note": note}
        for i, (text, sound, why) in enumerate(m["calls"], 1):
            ITEMS["%s:a%d" % (m["id"], i)] = {"id": "%s:a%d" % (m["id"], i), "kind": "advice", "module": m["id"], "track": t["id"],
                                             "q": text, "sound": bool(sound), "a": why, "note": ""}
        ch = dict(m["challenge"], module=m["id"])
        CHALLENGES[ch["id"]] = ch


_add_track(content_core.TRACK, content_core.MODULES, content_core.CAPSTONE)
for _pack in [content_context.PACK, content_rag.PACK, content_agents.PACK, content_evals.PACK, content_security.PACK,
              content_ops.PACK, content_data.PACK, content_product.PACK]:
    _add_track(_pack["track"], _pack["modules"], _pack["capstone"])
TRACKS.sort(key=lambda t: t["order"])


def module_items(module_id):
    m = MODULES[module_id]
    return ["%s:c%d" % (module_id, i) for i in range(1, len(m["cards"]) + 1)] + \
           ["%s:a%d" % (module_id, i) for i in range(1, len(m["calls"]) + 1)]


def track_items(track_id):
    out = []
    for mid in TRACK_BY_ID[track_id]["modules"]:
        out += module_items(mid)
    return out


def track_title(track_id):
    return FELLOW["title"] if track_id == "fellow" else TRACK_BY_ID[track_id]["title"]


def credential_name(track_id):
    return FELLOW["credential"] if track_id == "fellow" else TRACK_BY_ID[track_id]["credential"]


# ------------------------------------------------------------------------------------------- serialising
def item_public(item_id):
    it = ITEMS[item_id]
    m = MODULES[it["module"]]
    out = {"id": it["id"], "kind": it["kind"], "q": it["q"], "a": it["a"], "note": it["note"],
           "module": m["id"], "module_title": m["title"], "track": it["track"], "track_code": TRACK_BY_ID[it["track"]]["code"]}
    if it["kind"] == "advice":
        out["sound"] = it["sound"]
    return out


def challenge_public(ch):
    return {"id": ch["id"], "title": ch["title"], "fig": ch.get("fig") or "architect", "situation": ch["situation"],
            "ask": ch["ask"], "criteria": len(ch["rubric"]), "module": ch.get("module"),
            "capstone_of": ch.get("capstone_of")}


def marking(ch):
    """The sample answer and the criteria. Send these only after the learner has written an answer."""
    return {"model": ch["model"], "rubric": list(ch["rubric"])}


def case_brief(c):
    return {"id": c["id"], "title": c["title"], "company": c["company"], "year": c["year"], "role": c["role"],
            "tone": c["tone"], "summary": c["summary"]}


def track_brief(t):
    mods = [MODULES[mid] for mid in t["modules"]]
    return {"id": t["id"], "code": t["code"], "title": t["title"], "role": t["role"], "credential": t["credential"],
            "fig": t["fig"], "blurb": t["blurb"], "outcomes": t["outcomes"],
            "modules": [{"id": m["id"], "n": m["n"], "title": m["title"], "minutes": m["minutes"], "checked": FR.checked(m["id"])} for m in mods],
            "minutes": sum(m["minutes"] for m in mods) + 30,
            "items": sum(len(module_items(m["id"])) for m in mods), "challenges": len(mods) + 1}


def _example(ex):
    """A module's worked example for the page: {title, steps[], code, lang} or None."""
    if not ex:
        return None
    return {"title": ex["title"], "steps": list(ex["steps"]), "code": ex.get("code") or "", "lang": ex.get("lang") or ""}


def _lab_title(lab):
    from . import Labs
    return Labs.LAB_BY_ID[lab]["title"] if lab else ""


def _papers(module_id):
    from . import Practice
    return Practice.of_module(module_id)


def module_full(m):
    t = TRACK_BY_ID[m["track"]]
    idx = t["modules"].index(m["id"])
    nxt = t["modules"][idx + 1] if idx + 1 < len(t["modules"]) else None
    return {"id": m["id"], "n": m["n"], "title": m["title"], "minutes": m["minutes"], "fig": m["fig"], "summary": m["summary"],
            "briefing": m["briefing"], "do": m["do"], "dont": m["dont"], "sources": [{"label": s[0], "url": s[1]} for s in m["sources"]],
            "cases": [case_brief(CASE_BY_ID[c]) for c in m["cases"] if c in CASE_BY_ID],
            "track": {"id": t["id"], "title": t["title"], "code": t["code"], "count": len(t["modules"])},
            "next": {"id": nxt, "title": MODULES[nxt]["title"]} if nxt else None,
            "items": len(module_items(m["id"])), "cards": len(m["cards"]), "advice": len(m["calls"]), "lab": m.get("lab"),
            "example": _example(m.get("example")), "fresh": FR.of(m["id"], m["sources"]), "lab_title": _lab_title(m.get("lab")), "papers": _papers(m["id"]),
            "reading": [LIB.public(r) for r in LIB.RESOURCES if m["track"] in r[6]][:6],
            "challenge": {"id": m["challenge"]["id"], "title": m["challenge"]["title"]}}


# ------------------------------------------------------------------------------------------- progress
def user_states(user):
    """{item_id: card_state row} for one user."""
    return {r["item"]: r for r in app_tables.card_state.search(user=user)}


def user_progress(user):
    return {r["module"]: r for r in app_tables.module_progress.search(user=user)}


def module_status(module_id, states, prog):
    items = module_items(module_id)
    learned = sum(1 for i in items if i in states and (states[i]["box"] or 0) >= 1)
    mastered = sum(1 for i in items if i in states and (states[i]["box"] or 0) >= 4)
    p = prog.get(module_id)
    read = bool(p and p["read_at"])
    best = int(p["challenge_score"] or 0) if p else 0
    done = bool(p and p["completed_at"])
    steps = int(read) + int(learned == len(items)) + int(best >= PASS_CHALLENGE)
    return {"read": read, "learned": learned, "mastered": mastered, "total": len(items), "challenge": best,
            "challenge_passed": best >= PASS_CHALLENGE, "complete": done, "pct": int(round(100 * (
                (1 if read else 0) + learned / float(len(items)) + (1 if best >= PASS_CHALLENGE else 0)) / 3.0)), "steps": steps}


def track_status(track_id, states, prog, creds):
    t = TRACK_BY_ID[track_id]
    mods = [module_status(mid, states, prog) for mid in t["modules"]]
    done = sum(1 for s in mods if s["complete"])
    cred = creds.get(track_id)
    return {"modules_done": done, "modules": len(mods), "pct": int(round(sum(s["pct"] for s in mods) / float(len(mods)))),
            "exam_ready": done == len(mods), "certified": bool(cred), "credential": cred,
            "started": any(s["pct"] > 0 for s in mods)}


def user_credentials(user):
    """{track_id: {code, issued}} for valid (not revoked) credentials."""
    out = {}
    for r in app_tables.credentials.search(user=user):
        if not r["revoked"]:
            out[r["track"]] = {"code": r["code"], "issued": C.iso(r["issued"])}
    return out


# ------------------------------------------------------------------------------------------- public callables
@anvil.server.callable
def get_catalog():
    """All programs, with the signed-in member's progress."""
    me = C.me()
    out = [track_brief(t) for t in TRACKS]
    if me is not None:
        states, prog, creds = user_states(me), user_progress(me), user_credentials(me)
        for t in out:
            t["status"] = track_status(t["id"], states, prog, creds)
    return {"tracks": out, "cases": len(CASES), "signed_in": me is not None,
            "totals": {"modules": len(MODULES), "items": len(ITEMS), "challenges": len(CHALLENGES)}}


@anvil.server.callable
def get_track(track_id):
    t = TRACK_BY_ID.get(track_id)
    if t is None:
        return C.fail("That program doesn't exist.")
    me = C.me()
    out = track_brief(t)
    out["capstone"] = {"id": t["capstone"]["id"], "title": t["capstone"]["title"]}
    out["modules"] = [dict(module_full(MODULES[mid]), summary=MODULES[mid]["summary"]) for mid in t["modules"]]
    if me is not None:
        states, prog, creds = user_states(me), user_progress(me), user_credentials(me)
        for m in out["modules"]:
            m["status"] = module_status(m["id"], states, prog)
        out["status"] = track_status(track_id, states, prog, creds)
    return C.ok(track=out)


@anvil.server.callable
def get_module(module_id):
    m = MODULES.get(module_id)
    if m is None:
        return C.fail("That module doesn't exist.")
    me = C.me()
    out = module_full(m)
    if me is not None:
        out["status"] = module_status(module_id, user_states(me), user_progress(me))
    return C.ok(module=out)


@anvil.server.callable
def get_cases():
    by_case = {}
    for m in MODULES.values():
        for c in m["cases"]:
            by_case.setdefault(c, []).append({"id": m["id"], "title": m["title"]})
    return {"cases": [dict(case_brief(c), modules=by_case.get(c["id"], [])) for c in CASES]}


@anvil.server.callable
def get_case(case_id):
    c = CASE_BY_ID.get(case_id)
    if c is None:
        return C.fail("That incident file doesn't exist.")
    mods = [{"id": m["id"], "title": m["title"], "track": TRACK_BY_ID[m["track"]]["title"]} for m in MODULES.values() if case_id in m["cases"]]
    ids = [x["id"] for x in CASES]
    i = ids.index(case_id)
    return C.ok(case=dict(case_brief(c), story=c["story"], lesson=c["lesson"], modules=mods,
                          sources=[{"label": s[0], "url": s[1]} for s in c["sources"]],
                          prev=ids[i - 1] if i > 0 else None, next=ids[i + 1] if i + 1 < len(ids) else None))


# ------------------------------------------------------------------------------------------- the Library
@anvil.server.callable
def get_library():
    """Every curated resource, plus the program titles for the filter (and the member's saved ones)."""
    me = C.me()
    saved = []
    if me is not None:
        saved = [r["ref"] for r in app_tables.bookmarks.search(user=me)]
    return {"items": [LIB.public(r) for r in LIB.RESOURCES], "saved": saved,
            "tracks": [{"id": t["id"], "title": t["title"], "code": t["code"]} for t in TRACKS],
            "kinds": [{"id": k, "label": v} for k, v in LIB.KINDS.items()], "signed_in": me is not None}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def toggle_bookmark(ref):
    me = C.lock(C.require_user())
    if ref not in LIB.RES_BY_ID:
        return C.fail("Unknown resource.")
    row = app_tables.bookmarks.get(user=me, ref=ref)
    if row is not None:
        row.delete()
        return C.ok(saved=False)
    if len(app_tables.bookmarks.search(user=me)) >= 300:
        return C.fail("Your reading list is full (300). Remove a few first.")
    app_tables.bookmarks.add_row(user=me, ref=ref, created=C.now(), is_demo=False)
    return C.ok(saved=True)


# ------------------------------------------------------------------------------------------- the freshness ledger
@anvil.server.callable
def get_freshness():
    """#fresh: every module with the day its facts were read, its links, what ages first, and recent changes."""
    tracks, unreached, urls = [], [], set()
    for t in TRACKS:
        rows = []
        for mid in t["modules"]:
            m = MODULES[mid]
            d = FR.of(mid, m["sources"])
            urls.update(s[1] for s in m["sources"])
            unreached += d["unreached"]
            rows.append({"id": mid, "title": m["title"], "facts": d["facts"], "reread": d["reread"], "unreached": d["unreached"], "ages": d["ages"]})
        tracks.append({"id": t["id"], "title": t["title"], "modules": rows})
    return {"quarter": FR.quarter(C.now().date()), "links": FR.LINKS_OPENED, "sources": len(urls), "opened": len(urls - set(FR.UNREACHED)), "tracks": tracks, "unreached": unreached,
            "changes": [{"date": d, "module": m, "text": text} for d, m, text in FR.CHANGES]}
