"""Study plans: a week-by-week route through the programs, from the learner's background, hours a week and goal.

Stored on users.plan as {"background", "hours", "goal", "start" (ISO date), "skipped": {module: ISO date}, "checks": {module: {"day", "n"}}}.
The job somebody has now (background) and their goal both decide the order of the programs. A module is only taken off the plan after a
short check with an answer key (content_checks.py, NEED of 5 right, one try a day), never because of a job title. Skipping changes the
plan and nothing else: progress stays, and a certificate still needs every module, so that program's exam leaves the plan too. Each module counts as its reading
minutes + MODULE_EXTRA minutes (drills and the challenge); each program's final exam as EXAM_MINUTES.
"""
import datetime as dt
import hashlib

import anvil.server
import anvil.tables as tables

from . import common as C
from . import Curriculum as K
from . import Learning as L
from . import content_checks as CH
from . import content_library as LIB

MODULE_EXTRA = 50
EXAM_MINUTES = 45

BACKGROUNDS = {
    "software": "Backend or software engineer",
    "data": "Data scientist or ML engineer",
    "qa": "QA or test engineer",
    "new": "New to programming",
    "pm": "Product or engineering leader",
}
GOALS = {
    "job": "Land an AI engineering role",
    "ship": "Ship an AI feature at work",
    "lead": "Lead and review AI projects",
}
HOURS = [3, 5, 8, 12]

ORDER = {
    "job": ["core", "ctx", "rag", "agt", "evl", "ops", "sec", "adt", "prd"],
    "ship": ["core", "ctx", "rag", "evl", "prd", "sec", "agt", "ops", "adt"],
    "lead": ["core", "evl", "sec", "prd", "agt", "rag", "ops", "ctx", "adt"],
}
# what somebody in this job meets first; the plan mixes it with the goal's order
JOB_ORDER = {
    "software": ["core", "ops", "agt", "rag", "ctx", "sec", "evl", "prd", "adt"],
    "data": ["core", "adt", "evl", "rag", "ctx", "ops", "agt", "sec", "prd"],
    "qa": ["core", "evl", "sec", "prd", "agt", "rag", "ctx", "ops", "adt"],
}
JOB_WHY = {
    "software": "You already run services, so operations and agents come early. Search, tests and training follow.",
    "data": "You already know data and measuring, so training data and evaluation come early. Running it and security follow.",
    "qa": "You already know how things break, so evaluation and security come early. Building the parts follows.",
}
# modules this job often knows already: offered as a short check, never skipped by themselves
JOB_CHECKS = {
    "software": ["ops-reliability", "core-tools", "core-output"],
    "data": ["adt-data", "rag-measure", "evl-sets"],
    "qa": ["evl-sets", "evl-errors", "evl-observe"],
}
WARMUP = {
    "qa": ["applied-llms", "hamel-field", "huyen-aie"],
    "new": ["karpathy-intro", "3b1b", "hf-llm-course"],
    "software": ["karpathy-intro", "anth-courses", "huyen-aie"],
    "data": ["huyen-aie", "applied-llms", "hamel-field"],
    "pm": ["karpathy-intro", "applied-llms", "hamel-field"],
}


def _clean(background, hours, goal):
    if background not in BACKGROUNDS:
        return None, "Choose your background."
    if goal not in GOALS:
        return None, "Choose a goal."
    try:
        hours = int(hours)
    except (TypeError, ValueError):
        return None, "Choose how many hours a week you have."
    if hours not in HOURS:
        return None, "Choose how many hours a week you have."
    return {"background": background, "hours": hours, "goal": goal}, None


def order_of(background, goal):
    """Foundations first, then the programs that rank high for both the job and the goal."""
    want = ORDER[goal]
    job = JOB_ORDER.get(background, want)
    return sorted(want, key=lambda t: (t != "core", job.index(t) + want.index(t), job.index(t)))


def build(plan, user):
    """The schedule: weeks with modules (and exams), marked done from the member's progress."""
    states, prog, creds = K.user_states(user), K.user_progress(user), K.user_credentials(user)
    budget = plan["hours"] * 60
    skipped = plan.get("skipped") or {}
    off: list = []
    order = order_of(plan["background"], plan["goal"])
    steps: list = []
    for tid in order:
        t = K.TRACK_BY_ID[tid]
        left_out = False
        for mid in t["modules"]:
            m = K.MODULES[mid]
            st = K.module_status(mid, states, prog)
            if mid in skipped and not st["complete"]:
                off.append({"id": mid, "title": m["title"], "track": t["title"], "exam": not left_out})
                left_out = True
                continue
            steps.append({"kind": "module", "id": mid, "title": m["title"], "track": t["title"], "track_id": tid,
                          "minutes": m["minutes"] + MODULE_EXTRA, "done": st["complete"], "pct": st["pct"]})
        if left_out and tid not in creds:
            continue
        steps.append({"kind": "exam", "id": tid, "title": "Final exam: " + t["title"], "track": t["title"], "track_id": tid,
                      "minutes": EXAM_MINUTES, "done": tid in creds, "pct": 100 if tid in creds else 0})
    start = dt.date.fromisoformat(str(plan["start"])) if plan.get("start") else C.now().date()
    weeks: list = []
    cur: list = []
    used = 0
    for s in steps:
        mins = int(s["minutes"])
        if cur and used + mins > budget:
            weeks.append(cur)
            cur, used = [], 0
        cur.append(s)
        used += mins
    if cur:
        weeks.append(cur)
    today = C.now().date()
    out = []
    for i, w in enumerate(weeks):
        begins = start + dt.timedelta(days=7 * i)
        out.append({"n": i + 1, "begins": begins.isoformat(), "steps": w, "done": all(s["done"] for s in w),
                    "minutes": sum(s["minutes"] for s in w), "current": begins <= today < begins + dt.timedelta(days=7)})
    done_steps = sum(1 for s in steps if s["done"])
    nxt = next((s for s in steps if not s["done"]), None)
    ends = start + dt.timedelta(days=7 * len(weeks))
    behind = 0
    for w in out:
        if dt.date.fromisoformat(str(w["begins"])) + dt.timedelta(days=7) <= today and not w["done"]:
            behind += 1
    return {"weeks": out, "total_weeks": len(weeks), "ends": ends.isoformat(), "next": nxt, "behind": behind,
            "done_steps": done_steps, "total_steps": len(steps), "skipped": off, "order": [K.TRACK_BY_ID[t]["title"] for t in order],
            "warmup": [LIB.public(LIB.RES_BY_ID[r]) for r in WARMUP[plan["background"]] if r in LIB.RES_BY_ID]}


def _options():
    return {"backgrounds": [{"id": k, "label": v} for k, v in BACKGROUNDS.items()],
            "goals": [{"id": k, "label": v} for k, v in GOALS.items()], "hours": HOURS}


@anvil.server.callable(require_user=True)
def get_plan():
    me = C.require_user()
    plan = me["plan"] if isinstance(me["plan"], dict) else None
    out = {"options": _options(), "plan": None, "schedule": None}
    if plan and plan.get("background") in BACKGROUNDS and plan.get("goal") in GOALS and plan.get("hours") in HOURS:
        out["plan"] = {"background": plan["background"], "goal": plan["goal"], "hours": plan["hours"], "start": plan.get("start"),
                       "background_label": BACKGROUNDS[plan["background"]], "goal_label": GOALS[plan["goal"]], "why": JOB_WHY.get(plan["background"], "")}
        out["checks"] = _checks(plan, me)
        out["schedule"] = build(plan, me)
    return out


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_plan(background, hours, goal, client_day=None):
    me = C.lock(C.require_user())
    plan, err = _clean(background, hours, goal)
    if plan is None:
        return C.fail(err or "Check your choices.")
    old = me["plan"] if isinstance(me["plan"], dict) else {}
    plan["start"] = old.get("start") or L.today(client_day).isoformat()
    plan.update({k: old[k] for k in ("skipped", "checks") if old.get(k)})
    me["plan"] = plan
    return C.ok(**get_plan())


@anvil.server.callable(require_user=True)
@tables.in_transaction
def restart_plan(client_day=None):
    """Start the schedule again from this week (keeps the choices and the progress already made)."""
    me = C.lock(C.require_user())
    plan = dict(me["plan"]) if isinstance(me["plan"], dict) else None
    if not plan:
        return C.fail("Make a plan first.")
    plan["start"] = L.today(client_day).isoformat()
    me["plan"] = plan
    return C.ok(**get_plan())


# ------------------------------------------------------------------------------------------- short checks
def _checks(plan, user):
    """The modules this job is offered a check for, with where each one stands."""
    states, prog = K.user_states(user), K.user_progress(user)
    tried, skipped, today = plan.get("checks") or {}, plan.get("skipped") or {}, C.now().date().isoformat()
    return [{"id": m, "title": K.MODULES[m]["title"], "skipped": m in skipped, "complete": K.module_status(m, states, prog)["complete"],
             "last": (tried.get(m) or {}).get("n"), "wait": (tried.get(m) or {}).get("day") == today and m not in skipped} for m in JOB_CHECKS.get(plan["background"], [])]


def _mixed(module_id):
    """The questions with their options in a fixed mixed order, and the positions of the right ones."""
    out, right = [], []
    for i, (q, good, rest) in enumerate(CH.CHECKS[module_id]):
        opts = [good] + list(rest)
        order = sorted(range(len(opts)), key=lambda j: hashlib.sha256(("%s/%d/%d" % (module_id, i, j)).encode()).hexdigest())
        out.append({"q": q, "options": [opts[j] for j in order]})
        right.append(order.index(0))
    return out, right


@anvil.server.callable(require_user=True)
def get_check(module_id):
    C.require_user()
    if not isinstance(module_id, str) or module_id not in CH.CHECKS:
        return C.fail("There is no check for that module.")
    return C.ok(id=module_id, title=K.MODULES[module_id]["title"], questions=_mixed(module_id)[0], need=CH.NEED)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def answer_check(module_id, picks):
    """Enough right: the module leaves the weekly plan. One try a day (UTC), so guessing doesn't pay."""
    me = C.lock(C.require_user())
    plan = dict(me["plan"]) if isinstance(me["plan"], dict) else None
    if not plan:
        return C.fail("Make a plan first.")
    if not isinstance(module_id, str) or module_id not in CH.CHECKS:
        return C.fail("There is no check for that module.")
    right = _mixed(module_id)[1]
    if not isinstance(picks, (list, tuple)) or len(picks) != len(right) or not all(isinstance(p, int) and not isinstance(p, bool) and 0 <= p <= 3 for p in picks):
        return C.fail("Answer all %d questions first." % len(right))
    tried, today = dict(plan.get("checks") or {}), C.now().date().isoformat()
    if (tried.get(module_id) or {}).get("day") == today:
        return C.fail("You tried this check today. Read the module, or come back tomorrow.")
    n = sum(1 for a, b in zip(picks, right) if a == b)
    tried[module_id] = {"day": today, "n": n}
    plan["checks"] = tried
    if n >= CH.NEED:
        plan["skipped"] = dict(plan.get("skipped") or {}, **{module_id: today})
    me["plan"] = plan
    return C.ok(n=n, of=len(right), passed=n >= CH.NEED, **{k: v for k, v in get_plan().items() if k != "ok"})


@anvil.server.callable(require_user=True)
@tables.in_transaction
def unskip_module(module_id):
    me = C.lock(C.require_user())
    plan = dict(me["plan"]) if isinstance(me["plan"], dict) else {}
    if not isinstance(module_id, str) or module_id not in (plan.get("skipped") or {}):
        return C.fail("That module is on your plan already.")
    plan["skipped"] = {k: v for k, v in plan["skipped"].items() if k != module_id}
    me["plan"] = plan
    return C.ok(**get_plan())


def plan_brief(user):
    """For the dashboard: this week's steps and the next step, or None."""
    plan = user["plan"] if isinstance(user["plan"], dict) else None
    if not plan or plan.get("background") not in BACKGROUNDS:
        return None
    s = build(plan, user)
    week = next((w for w in s["weeks"] if w["current"]), None) or next((w for w in s["weeks"] if not w["done"]), None)
    return {"week": week, "total_weeks": s["total_weeks"], "ends": s["ends"], "behind": s["behind"],
            "done_steps": s["done_steps"], "total_steps": s["total_steps"], "goal_label": GOALS[plan["goal"]]}
