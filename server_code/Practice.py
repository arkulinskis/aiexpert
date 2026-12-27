"""Practice with an answer kept on the server: broken systems (#labs/broken), code reviews (#labs/review), the incident of the
month (#month) and paper pages (#papers).

One row per person, kind and exercise in practice_runs ("broken" | "review" | "month" | "paper"): score is the best so far, detail
holds small facts (tries, first score, given up), never what somebody wrote. Rows are only written inside a transaction that
locks the person first (C.lock), so two windows can't make two rows.
"""
import datetime as dt
import hashlib
import itertools

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables, TransactionConflict

from . import common as C
from . import Curriculum as K
from . import Learning as L
from . import content_broken as B
from . import content_monthly as MO
from . import content_papers as P
from . import content_reviews as R
from . import content_cases as CC

XP_SOLVED = {"broken": 25, "review": 5, "month": 10}


def mine(user):
    """{(kind, ref): {"score", ...detail}} for one person; empty while the table still waits for "Accept" in Anvil."""
    if user is None:
        return {}
    try:
        return {(r["kind"], r["ref"]): dict(r["detail"] or {}, score=int(r["score"] or 0)) for r in app_tables.practice_runs.search(user=user)}
    except TransactionConflict:
        raise
    except Exception as e:
        print("practice_runs can't be read: %r" % (e,))
        return {}


def _keep(me, kind, ref, score, change, day):
    """Best score, one row. Returns the XP gained: only for the first good result. Call inside a transaction after C.lock."""
    r = app_tables.practice_runs.get(user=me, kind=kind, ref=ref)
    if r is None:
        r = app_tables.practice_runs.add_row(user=me, kind=kind, ref=ref, score=0, detail={}, created=C.now(), updated=C.now(), is_demo=False)
    d = dict(r["detail"] or {})
    d["tries"] = min(999, int(d.get("tries") or 0) + 1)
    d.setdefault("first", score)
    d.update(change)
    gained = XP_SOLVED[kind] if score >= 70 and not d.get("gave_up") and not d.get("xp") else 0
    if gained:
        d["xp"] = True
        L.add_xp(me, gained, day)
    r.update(score=max(int(r["score"] or 0), score), detail=d, updated=C.now())
    return gained


# ------------------------------------------------------------------------------------------- broken systems
def _read(x):
    """The lesson behind an exercise. Its name is a hint, so it goes out only with the answer."""
    return {"id": x["module"], "title": K.MODULES[x["module"]]["title"]}


def lab_data(lab_id, me):
    """What the lab page needs besides its description (Labs.get_lab)."""
    got = mine(me)
    if lab_id == "broken":
        return {"labs": [dict(B.public(x), mine=got.get(("broken", x["id"]))) for x in B.LABS], "signed_in": me is not None}
    if lab_id == "review":
        return {"reviews": [dict(R.public(x), mine=got.get(("review", x["id"])), **({"read": _read(x)} if x.get("sample") else {})) for x in R.REVIEWS],
                "kinds": [{"id": k, "text": v} for k, v in R.KINDS], "signed_in": me is not None}
    return {}


def good_config(lab):
    """A set of settings that passes everything, close to the broken one (few changes)."""
    ids = [s[0] for s in lab["settings"]]
    every = (dict(zip(ids, v)) for v in itertools.product(*[[o[0] for o in s[3]] for s in lab["settings"]]))
    return min((c for c in every if B.GOOD[lab["id"]](c)), key=lambda c: sum(c[k] != lab["broken"][k] for k in ids))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def broken_hand_in(lab_id, causes, config, client_day=None):
    """Check a repair: the causes someone picked and the settings they chose. Sends the hidden tests, which the page then shows."""
    me = C.lock(C.require_user())
    lab = B.LAB_BY_ID.get(lab_id) if isinstance(lab_id, str) else None
    if lab is None:
        return C.fail("That system doesn't exist.")
    if C.rate_limited("hand_in", 60, 3600):
        return C.fail("That's a lot of repairs in one hour. Take a short break and read the logs.")
    known = {c[0]: c[2] for c in lab["causes"]}
    picked = {c for c in causes if isinstance(c, str) and c in known} if isinstance(causes, (list, tuple)) else set()
    if not picked:
        return C.fail("Tick at least one cause first.")
    real = {c for c, r in known.items() if r}
    works, found = bool(B.GOOD[lab_id](B.clean(lab, config))), len(picked & real)
    wrong = len(picked - real)
    solved = works and picked == real
    score = 100 if solved else int(round((50 if works else 0) + 50.0 * max(0, found - wrong) / len(real)))
    score = score if solved else min(score, 65)
    gained = _keep(me, "broken", lab_id, score, {"solved": True} if solved else {}, L.today(client_day))
    out = {"hidden": lab["hidden"], "solved": solved, "works": works, "found": found, "real": len(real), "wrong": wrong, "xp": gained}
    if solved:
        out["debrief"] = dict(B.debrief(lab), read=_read(lab))
    return C.ok(**out)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def broken_answer(lab_id, client_day=None):
    """Give up: the real causes and settings that work. It is written down, and this system no longer gives XP."""
    me = C.lock(C.require_user())
    lab = B.LAB_BY_ID.get(lab_id) if isinstance(lab_id, str) else None
    if lab is None:
        return C.fail("That system doesn't exist.")
    solved = (mine(me).get(("broken", lab_id)) or {}).get("solved")
    if not solved:
        _keep(me, "broken", lab_id, 0, {"gave_up": True}, L.today(client_day))
    return C.ok(debrief=dict(B.debrief(lab), read=_read(lab)), config=good_config(lab), hidden=lab["hidden"])


# ------------------------------------------------------------------------------------------- code reviews
@anvil.server.callable(require_user=True)
@tables.in_transaction
def review_answer(review_id, approve, line=None, kind=None, client_day=None):
    me = C.lock(C.require_user())
    x = R.REVIEW_BY_ID.get(review_id) if isinstance(review_id, str) else None
    if x is None:
        return C.fail("That pull request doesn't exist.")
    if not isinstance(approve, bool):
        return C.fail("Choose: approve, or ask for a change.")
    line = int(C.number(line, 0, 0, 200))
    if not approve and (not line or kind not in R.KIND_NAME):
        return C.fail("Choose the line and what is wrong with it.")
    if C.rate_limited("review", 120, 3600):
        return C.fail("That's a lot of reviews in one hour. Take a short break.")
    g = R.grade(x, approve, line, kind)
    gained = _keep(me, "review", review_id, g["score"], {}, L.today(client_day))
    return C.ok(grade=g, answer=R.answer(x), read=_read(x), xp=gained, first=(mine(me).get(("review", review_id)) or {}).get("first"))


# ------------------------------------------------------------------------------------------- the incident of the month
def _shuffled(mid, i, step):
    """The options in a fixed mixed order, and the position of the right one."""
    opts = [step[1]] + list(step[2])
    order = sorted(range(len(opts)), key=lambda j: hashlib.sha256(("%s|%d|%d" % (mid, i, j)).encode()).hexdigest())
    return [opts[j] for j in order], order.index(0)


def month_name(m):
    return dt.date(2000, m, 1).strftime("%B")


def month_brief(client_day=None, me=None):
    day = L.today(client_day)
    x = MO.for_month(day.year, day.month)
    got = mine(me).get(("month", x["id"])) if me is not None else None
    return {"id": x["id"], "title": x["title"], "company": x["company"], "month": month_name(day.month), "story": x["story"], "score": got["score"] if got else None}


@anvil.server.callable
def get_month(month_id=None, client_day=None):
    """This month's invented incident, or another one of the twelve by id."""
    day, me = L.today(client_day), C.me()
    now = MO.for_month(day.year, day.month)
    x = now if not month_id else MO.MONTH_BY_ID.get(month_id) if isinstance(month_id, str) else None
    if x is None:
        return C.fail("That incident doesn't exist.")
    got = mine(me)
    case, m = CC.CASE_BY_ID[x["case"]], K.MODULES[x["module"]]
    return C.ok(item={"id": x["id"], "title": x["title"], "company": x["company"], "story": x["story"], "clues": x["clues"], "month": month_name(MO.MONTHS.index(x) + 1),
                      "current": x is now, "steps": [{"q": s[0], "options": _shuffled(x["id"], i, s)[0]} for i, s in enumerate(x["steps"])],
                      "case": {"id": case["id"], "title": case["title"], "company": case["company"]}, "module": {"id": m["id"], "title": m["title"]}},
                mine=got.get(("month", x["id"])), signed_in=me is not None,
                others=[{"id": y["id"], "title": y["title"], "month": month_name(i + 1), "now": y is now, "score": (got.get(("month", y["id"])) or {}).get("score")}
                        for i, y in enumerate(MO.MONTHS)])


@anvil.server.callable
def answer_month(month_id, picks, client_day=None):
    """Everybody can answer; a member's result is kept."""
    x = MO.MONTH_BY_ID.get(month_id) if isinstance(month_id, str) else None
    if x is None:
        return C.fail("That incident doesn't exist.")
    if not isinstance(picks, (list, tuple)) or len(picks) != 3 or not all(isinstance(p, int) and not isinstance(p, bool) and 0 <= p <= 3 for p in picks):
        return C.fail("Answer all three questions first.")
    if C.rate_limited("month", 60, 3600):
        return C.fail("That's a lot of answers in one hour. Take a short break.")
    right = [_shuffled(x["id"], i, s)[1] for i, s in enumerate(x["steps"])]
    n = sum(1 for a, b in zip(picks, right) if a == b)
    gained = _keep_month(month_id, int(round(100 * n / 3.0)), L.today(client_day)) if C.me() is not None else 0
    return C.ok(right=right, n=n, xp=gained)


@tables.in_transaction
def _keep_month(month_id, score, day):
    return _keep(C.lock(C.require_user()), "month", month_id, score, {}, day)


# ------------------------------------------------------------------------------------------- papers
@anvil.server.callable
def get_papers():
    return {"read_on": P.READ_ON, "papers": [P.brief(p) for p in P.PAPERS]}


@anvil.server.callable
def get_paper(paper_id):
    p = P.PAPER_BY_ID.get(paper_id) if isinstance(paper_id, str) else None
    if p is None:
        return C.fail("That paper isn't here.")
    i = P.PAPERS.index(p)
    return C.ok(paper=dict({k: v for k, v in p.items() if k != "not"}, avoid=p["not"], read_on=P.READ_ON,
                           modules=[{"id": m, "title": K.MODULES[m]["title"], "track": K.TRACK_BY_ID[K.MODULES[m]["track"]]["title"]} for m in p["modules"]]),
                next=P.brief(P.PAPERS[(i + 1) % len(P.PAPERS)]))


def of_module(module_id):
    """Papers that belong to a module (its page links to them)."""
    return [{"id": p["id"], "title": p["title"]} for p in P.PAPERS if module_id in p["modules"]]
