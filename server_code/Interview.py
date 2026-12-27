"""Interview rooms (#interview): a timed mock system design interview in writing.

    ask       the learner writes their own questions; the interviewer (fixed answers in content_interviews.py) replies.
              Which topic a question is about is found by matching words, nothing smarter, and the page says so. If no
              word matches, the learner picks the topic from the list, and it counts as "with a hint".
    design    they write the design (suggested 20 minutes, never cut off)
    twist     one curveball, from a decisive topic they did not ask about if there is one
    debrief   what they never asked and why it mattered, a sample answer, and six criteria they tick themselves
    done      the self-rating is saved

The sample answer, the criteria and the reasons are sent only from the debrief on, after both answers are written.
Times come from the server. Rooms in FREE_ROOMS are free; the others need lifetime access (open to everyone
until payments are switched on; accounts from before that day keep them). Nothing here is read by a person or by a model.
"""
import datetime as dt
import re

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Learning as L
from . import Lifetime
from . import content_interviews as I

MAX_QUESTIONS = 10
MIN_DESIGN, MIN_REPLY = 150, 40
SOFT_MINUTES = {"ask": 5, "design": 20, "twist": 5}
XP_FIRST, XP_AGAIN = 40, 10
TIES = ["privacy", "errors", "latency", "freshness", "actions", "scale", "budget", "data", "goal"]   # broad words like "data" lose a draw
KEEP = 60                 # interviews kept per person


def match_topics(question):
    """Which topics a question is about: [best] or [best, second]. Whole words and phrases; longer phrases weigh more."""
    q = " " + re.sub(r"[^a-z0-9]+", " ", question.lower()) + " "
    scores = {}
    for t, (_name, _ask, words) in I.TOPICS.items():
        hits = [w for w in words if " " + w.replace("-", " ") + " " in q]
        s = sum(len(re.split(r"[ -]", w)) ** 2 for w in hits)
        if s:
            scores[t] = s
    order = sorted(scores, key=lambda t: (-scores[t], TIES.index(t)))
    return order[:1] + [t for t in order[1:2] if scores[t] >= 2 or scores[t] == scores[order[0]]]


def _open(room, user):
    return room["free"] or Lifetime.unlocked(user, was_free=True)


def _brief(room, user):
    return {"id": room["id"], "title": room["title"], "free": room["free"], "opening": room["opening"],
            "open": bool(_open(room, user))}


def _asked(data):
    """topic -> True if the learner asked it in their own words, False if they picked it from the list."""
    out = {}
    for q in data.get("log") or []:
        for t in q["topics"]:
            out[t] = out.get(t, False) or not q["hint"]
    return out


def _pick_twist(room, asked):
    crit = [t for t in I.TOPIC_ORDER if t in room["critical"]]
    missed = [t for t in crit if t not in asked]
    hinted = [t for t in crit if not asked.get(t)]
    return (missed or hinted or crit)[0]


def _row(row_id):
    me = C.require_user()
    r = C.row_by_id(app_tables.interviews, row_id)
    if r is None or r["user"] != me or r["room"] not in I.ROOM_BY_ID:
        return me, None, {}
    return me, r, I.ROOM_BY_ID[r["room"]]


def _public(r):
    """Everything the page may know at this stage, and no more."""
    room, d = I.ROOM_BY_ID[r["room"]], r["data"] or {}
    asked = _asked(d)
    stage = r["stage"]
    since = d.get("since") or C.iso(r["started"])
    out = {"id": r.get_id(), "room": {"id": room["id"], "title": room["title"], "opening": room["opening"]}, "stage": stage,
           "started": C.iso(r["started"]), "since": since, "soft_minutes": SOFT_MINUTES.get(stage, 0),
           "elapsed": max(0, int((C.now() - dt.datetime.fromisoformat(since)).total_seconds())),
           "log": [{"q": q["q"], "a": [room["facts"][t] for t in q["topics"]], "hint": q["hint"]} for q in d.get("log") or []],
           "questions_left": MAX_QUESTIONS - len(d.get("log") or []), "design": d.get("design") or "", "reply": d.get("reply") or "",
           "minutes": d.get("minutes") or {}}
    if stage in ("twist", "debrief", "done"):
        out["twist"] = room["critical"][d["twist"]]["twist"]
    if stage in ("debrief", "done"):
        crit = []
        for t in I.TOPIC_ORDER:
            if t in room["critical"]:
                crit.append({"topic": I.TOPICS[t][0], "ask": I.TOPICS[t][1], "why": room["critical"][t]["why"], "fact": room["facts"][t],
                             "how": "missed" if t not in asked else ("asked" if asked[t] else "hint")})
        out.update(critical=crit, asked_well=sum(1 for c in crit if c["how"] == "asked"), look=room["critical"][d["twist"]]["look"],
                   model=list(room["model"]), rubric=list(room["rubric"]), points=d.get("points") or [], score=int(r["score"] or 0))
    return out


def _move(r, stage, **data):
    """Next stage: note how many minutes the last one took."""
    d = dict(r["data"] or {})
    since = dt.datetime.fromisoformat(d.get("since") or C.iso(r["started"]))
    minutes = dict(d.get("minutes") or {})
    minutes[r["stage"]] = round(max(0.0, (C.now() - since).total_seconds()) / 60.0, 1)
    d.update(data, minutes=minutes, since=C.iso(C.now()))
    r.update(stage=stage, data=d)


@anvil.server.callable
def get_interviews():
    """The rooms, and the member's own interviews (newest first)."""
    me = C.me()
    out = {"rooms": [_brief(r, me) for r in I.ROOMS], "signed_in": me is not None, "mine": [],
           "steps": SOFT_MINUTES, "max_questions": MAX_QUESTIONS}
    if me is not None:
        try:
            rows = list(app_tables.interviews.search(tables.order_by("started", ascending=False), user=me))
        except AttributeError:
            rows, out["unavailable"] = [], True    # the table arrives with the Schema Mismatch step in Anvil
        for r in rows:
            if r["room"] in I.ROOM_BY_ID:
                out["mine"].append({"id": r.get_id(), "title": I.ROOM_BY_ID[r["room"]]["title"], "room": r["room"], "stage": r["stage"],
                                    "started": C.iso(r["started"]), "score": int(r["score"] or 0), "asked_well": int(r["asked_well"] or 0)})
    return out


@anvil.server.callable(require_user=True)
def start_interview(room_id):
    """A new interview, or the unfinished one in this room."""
    me = C.require_user()
    room = I.ROOM_BY_ID.get(room_id)
    if room is None:
        return C.fail("That interview room doesn't exist.")
    if not _open(room, me):
        return C.fail("This room is part of lifetime access. Two rooms are free.")
    return _start(room_id)


@tables.in_transaction
def _start(room_id):
    me = C.lock(C.require_user())
    mine = list(app_tables.interviews.search(user=me))
    for r in mine:
        if r["room"] == room_id and r["stage"] != "done":
            return C.ok(interview=_public(r), resumed=True)
    if len(mine) >= KEEP:
        return C.fail("You have %d saved interviews. Delete an old one first." % KEEP)
    if C.rate_limited("interview", 12, 3600):
        return C.fail("That's a lot of interviews in one hour. Take a break and come back.")
    r = app_tables.interviews.add_row(user=me, room=room_id, stage="ask", started=C.now(), finished=None, score=0, asked_well=0,
                                      data={"log": [], "since": C.iso(C.now())}, is_demo=False)
    return C.ok(interview=_public(r), resumed=False)


@anvil.server.callable(require_user=True)
def get_interview(row_id):
    _me, r, _room = _row(row_id)
    if r is None:
        return C.fail("That interview isn't yours or was deleted.")
    return C.ok(interview=_public(r))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def ask_interviewer(row_id, question, topic=None):
    """One question. If no topic matches, the reply is {unclear, topics} and nothing is counted."""
    _me, r, room = _row(row_id)
    if r is None:
        return C.fail("That interview isn't yours or was deleted.")
    if r["stage"] != "ask":
        return C.fail("The questions are over in this interview.")
    q = C.text(question, 300)
    if len(q) < 8:
        return C.fail("Write a full question.")
    d = dict(r["data"] or {})
    log = list(d.get("log") or [])
    if len(log) >= MAX_QUESTIONS:
        return C.fail("That was your last question. Go on to your design.")
    if topic is not None:
        if topic not in I.TOPICS:
            return C.fail("Pick one of the topics in the list.")
        topics, hint = [topic], True
    else:
        topics, hint = match_topics(q), False
        if not topics:
            return C.ok(unclear=True, topics=[{"id": t, "name": v[0]} for t, v in I.TOPICS.items()])
    log.append({"q": q, "topics": topics, "hint": hint})
    d["log"] = log
    r["data"] = d
    return C.ok(unclear=False, interview=_public(r))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def end_questions(row_id):
    _me, r, _room = _row(row_id)
    if r is None:
        return C.fail("That interview isn't yours or was deleted.")
    if r["stage"] == "ask":
        _move(r, "design")
    return C.ok(interview=_public(r))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def submit_design(row_id, text):
    _me, r, room = _row(row_id)
    if r is None:
        return C.fail("That interview isn't yours or was deleted.")
    if r["stage"] != "design":
        return C.fail("Your design is already handed in." if r["stage"] != "ask" else "Finish your questions first.")
    text = C.text(text, 8000, multiline=True)
    if len(text) < MIN_DESIGN:
        return C.fail("Write your design first: at least %d characters." % MIN_DESIGN)
    _move(r, "twist", design=text, twist=_pick_twist(room, _asked(r["data"] or {})))
    return C.ok(interview=_public(r))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def submit_reply(row_id, text):
    _me, r, _room = _row(row_id)
    if r is None:
        return C.fail("That interview isn't yours or was deleted.")
    if r["stage"] != "twist":
        return C.fail("There is no open curveball in this interview.")
    text = C.text(text, 4000, multiline=True)
    if len(text) < MIN_REPLY:
        return C.fail("Write your reply first: a few sentences are enough (%d characters)." % MIN_REPLY)
    _move(r, "debrief", reply=text)
    return C.ok(interview=_public(r))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def rate_interview(row_id, points, client_day=None):
    """The learner's own rating against the six criteria closes the interview."""
    me, r, room = _row(row_id)
    if r is None:
        return C.fail("That interview isn't yours or was deleted.")
    if r["stage"] != "debrief":
        return C.fail("This interview is already rated." if r["stage"] == "done" else "Finish the interview first.")
    clean, score = L.score_points(points, len(room["rubric"]))
    first = not any(x["stage"] == "done" for x in app_tables.interviews.search(user=me, room=r["room"]))
    asked = _asked(r["data"] or {})
    _move(r, "done", points=clean)
    r.update(finished=C.now(), score=score, asked_well=sum(1 for t in room["critical"] if asked.get(t)))
    gained = XP_FIRST if first else XP_AGAIN
    L.add_xp(me, gained, L.today(client_day))
    return C.ok(interview=_public(r), xp_gained=gained)


@anvil.server.callable(require_user=True)
def delete_interview(row_id):
    _me, r, _room = _row(row_id)
    if r is None:
        return C.fail("That interview isn't yours or was deleted.")
    r.delete()
    return C.ok()
