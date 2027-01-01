"""Server tests against the strict mock of Anvil (tools/testing/mock).

    python tools/testing/test_server.py          -> prints ALL OK, or the first failure

call(name, ...) runs a server function the way the browser does: by name, with require_user enforced,
and the reply must be JSON (a datetime or a row in a reply fails here, like it would break the page).
Add tests for every new server function: the happy path, bad input, and someone who isn't allowed.
"""
import datetime as dt
import importlib
import json
import os
import pathlib
import shutil
import sys
import tempfile

HERE = pathlib.Path(__file__).resolve().parent
PROJECT = HERE.parents[1]
_tmp = pathlib.Path(tempfile.mkdtemp())
shutil.copytree(PROJECT / "server_code", _tmp / "app")
(_tmp / "app" / "__init__.py").write_text("")
os.environ["ANVIL_APP_YAML"] = str(PROJECT / "anvil.yaml")  # the mock's tables follow the app's own schema
sys.path[:0] = [str(HERE / "mock"), str(_tmp)]
import anvil.server  # noqa: E402
import anvil.users  # noqa: E402
import anvil.secrets  # noqa: E402
anvil.secrets.SECRETS["admin_emails"] = "admin@example.com"  # the App Secret, faked
from anvil.tables import app_tables as T  # noqa: E402

M = {p.stem: importlib.import_module("app." + p.stem) for p in sorted((PROJECT / "server_code").glob("*.py"))}
now = dt.datetime.now(dt.timezone.utc)


def call(name, *args):
    r = anvil.server.call(name, *args)
    json.dumps(r)  # strict: must be JSON-able
    return r


def as_user(row):
    anvil.users.CURRENT[0] = row
    anvil.server.session.use(row.get_id() if row is not None else None)


def denied(name, *args):
    try:
        call(name, *args)
    except anvil.server.PermissionDenied:
        return True
    return False


def ok(r, msg=""):
    assert isinstance(r, dict) and r.get("ok"), (msg, r)
    return r


def bad(r, msg=""):
    assert isinstance(r, dict) and r.get("ok") is False and r.get("error"), (msg, r)
    return r


def person(email, name=None, **kw):
    return T.users.add_row(email=email, enabled=True, signed_up=now, display_name=name, **kw)


# ---------------------------------------------------------------------------------- accounts
admin = person("admin@example.com", "The Admin")
ana = person("ana@example.com", "Ana")
bob = person("bob@example.com")

as_user(None)
assert call("get_me") is None
assert denied("update_profile", "X")
as_user(admin)
assert call("get_me")["is_admin"] is True, "ADMIN_EMAILS become admins on first sign-in"
as_user(ana)
me = call("get_me")
assert me["name"] == "Ana" and me["is_admin"] is False
assert ana["last_seen"] is not None
as_user(bob)
assert call("get_me")["name"] == "", "a name is never made from the email address"
bad(call("update_profile", " x "))
assert ok(call("update_profile", "  Bob   Stone "))["me"]["name"] == "Bob Stone"

# ---------------------------------------------------------------------------------- feedback
as_user(None)
bad(call("submit_feedback", "bug", "hi"))
ok(call("submit_feedback", "bug", "The button is broken", "guest@example.com", {"page": "#home", "evil": "x" * 9999}))
fb = T.feedback.search()[0]
assert fb["name"] == "Guest" and fb["email"] == "guest@example.com" and "evil" not in fb["context"] and fb["status"] == "new"
for i in range(4):
    ok(call("submit_feedback", "idea", "Idea number %d" % i))
bad(call("submit_feedback", "idea", "One too many this hour"), "rate limit")
as_user(ana)
ok(call("submit_feedback", "nonsense-kind", "Signed-in feedback"))
assert T.feedback.get(message="Signed-in feedback")["kind"] == "other"
assert denied("list_feedback")
as_user(admin)
lst = call("list_feedback")
assert lst["counts"]["new"] == 6 and len(lst["items"]) == 6
fid = lst["items"][0]["id"]
ok(call("set_feedback_status", fid, "done", "Fixed it"))
assert call("list_feedback", "done")["items"][0]["note"] == "Fixed it"
bad(call("set_feedback_status", fid, "weird"))
bad(call("set_feedback_status", "nope", "done"))
ok(call("delete_feedback", fid))
assert len(call("list_feedback")["items"]) == 5

# ---------------------------------------------------------------------------------- admin
as_user(ana)
for fn, args in [("admin_overview", ()), ("list_users", ()), ("set_admin", (bob.get_id(), True)), ("demo_load", ()), ("demo_remove", ())]:
    assert denied(fn, *args), fn
as_user(admin)
ov = call("admin_overview")
assert ov["users"] == 3 and ov["admins"] == 1 and ov["feedback_new"] == 5 and ov["learners"] == 0
assert len(call("list_users")["users"]) == 3 and len(call("list_users", "bob")["users"]) == 1
ok(call("set_admin", bob.get_id(), True))
assert bob["is_admin"] is True
bad(call("set_admin", admin.get_id(), False), "can't remove your own admin")
ok(call("set_enabled", bob.get_id(), False))
assert bob["enabled"] is False
bad(call("set_enabled", admin.get_id(), False))
ok(call("set_enabled", bob.get_id(), True))
ok(call("set_admin", bob.get_id(), False))
assert bob["is_admin"] is False

# ---------------------------------------------------------------------------------- demo data
K = M["Curriculum"]
as_user(None)
hon = call("get_honour_roll")
assert M["DemoData"].state() == "loaded", "demo loads on first visit"
assert len(hon["items"]) == 5 and all(i["demo"] for i in hon["items"])
as_user(admin)
ok(call("demo_remove"))
assert M["DemoData"].state() == "removed" and not T.users.search(is_demo=True) and not T.credentials.search()
as_user(None)
call("get_honour_roll")
assert M["DemoData"].state() == "removed", "removed demo data doesn't come back by itself"
as_user(admin)
ok(call("demo_load"))
n_creds = len(T.credentials.search())
ok(call("demo_load"))
assert len(T.credentials.search()) == n_creds, "reloading replaces the demo instead of doubling it"
assert call("get_credential", M["DemoData"].FELLOW_CODE)["title"] == "AI Architect"

# ---------------------------------------------------------------------------------- curriculum (public)
assert len(K.TRACKS) == 9 and len(K.MODULES) == 36
for mid, m in K.MODULES.items():
    assert len(m["cards"]) >= 8 and len(m["calls"]) == 3 and len(m["challenge"]["rubric"]) >= 4, mid
    ex = m.get("example")
    assert ex and ex["title"] and len(ex["steps"]) >= 4, mid      # every module has a worked example (2026-11-28)
    assert all(c in M["content_cases"].CASE_BY_ID for c in m["cases"]), mid
    assert m["fig"] and m["challenge"]["fig"] and len(m["sources"]) >= 2, mid
    assert not m.get("lab") or m["lab"] in M["Labs"].LAB_BY_ID, mid
for t in K.TRACKS:
    assert len(t["capstone"]["rubric"]) >= 4 and t["fig"]
assert len(set(K.CHALLENGES)) == 36 + 9
assert len(K.ITEMS) == 36 * 11
as_user(None)
cat = call("get_catalog")
assert len(cat["tracks"]) == 9 and "status" not in cat["tracks"][0] and cat["totals"]["items"] == len(K.ITEMS)
tr = ok(call("get_track", "rag"))["track"]
assert tr["code"] == "RAG" and len(tr["modules"]) == 4 and "status" not in tr
bad(call("get_track", "nope"))
mod = ok(call("get_module", "core-tokens"))["module"]
assert mod["briefing"] and mod["sources"] and mod["next"]["id"] == "core-output" and mod["lab"] == "cost" and mod["reading"] and "status" not in mod
assert mod["example"]["steps"] and mod["example"]["code"] and mod["cards"] == 8
assert ok(call("get_module", "prd-voice"))["module"]["track"]["code"] == "PRD"
bad(call("get_module", "nope"))
cs = call("get_cases")["cases"]
assert len(cs) >= 21 and any(c["modules"] for c in cs)
assert all(c["sources"] for c in M["content_cases"].CASES)
case = ok(call("get_case", "aircanada"))["case"]
assert case["story"] and case["sources"] and case["next"]
bad(call("get_case", "nope"))
for fn, args in [("get_dashboard", ()), ("get_study", ("review",)), ("rate_item", ("core-tokens:c1", True)), ("mark_read", ("core-tokens",)),
                 ("get_challenge", ("ch-core-tokens",)), ("submit_challenge", ("ch-core-tokens", "x" * 50, [True])), ("get_exam", ("core",)),
                 ("submit_exam", ("x", {}, "y", [], True)), ("my_credentials", ()), ("admin_credentials", ()), ("admin_set_revoked", ("x", True)),
                 ("toggle_bookmark", ("huyen-aie",)), ("save_lab_run", ("cost", 100)), ("get_plan", ()), ("save_plan", ("software", 5, "job")),
                 ("restart_plan", ())]:
    assert denied(fn, *args), fn
nf = call("get_credential", "AIX-NOPE-0000-AAAAAA")
assert nf["found"] is False

# ---------------------------------------------------------------------------------- learning
as_user(ana)
today = dt.date.today().isoformat()
d = call("get_dashboard", today)
assert d["due"] == 0 and d["next"]["id"] == "core-tokens" and d["me"]["rank"]["rank"] == "Prompt Tinkerer" and len(d["tracks"]) == 9
assert len(d["honour"]) >= 1 and d["case"]["id"]
st = ok(call("get_study", "core-tokens", today))
assert len(st["items"]) == len(K.module_items("core-tokens")) and all(i["box"] is None for i in st["items"])
assert any(i["kind"] == "advice" and "sound" in i for i in st["items"])
bad(call("get_study", "nope"))
bad(call("rate_item", "nope:c1", True))
r1 = ok(call("rate_item", "core-tokens:c1", True, today))
assert r1["box"] == 1 and r1["due"] > today and not r1["module_completed"]
r2 = ok(call("rate_item", "core-tokens:c2", False, today))
assert r2["box"] == 0 and r2["due"] == today
assert ok(call("get_study", "review", today))["items"][0]["id"] == "core-tokens:c2", "a missed card is due today"
ok(call("rate_item", "core-tokens:c1", False, today))
assert T.card_state.get(user=ana, item="core-tokens:c1")["lapses"] == 1
bad(call("mark_read", "nope"))
assert ok(call("mark_read", "core-tokens", today))["first"] is True
assert ok(call("mark_read", "core-tokens", today))["first"] is False
ch = ok(call("get_challenge", "ch-core-tokens"))
assert ch["challenge"]["criteria"] >= 4 and ch["best"] == 0 and ch["module"]["id"] == "core-tokens"
bad(call("get_challenge", "cap-core"), "capstones are only in exams")
bad(call("submit_challenge", "ch-core-tokens", "too short", [True]))
low = ok(call("submit_challenge", "ch-core-tokens", "I would delegate the pricing test and slow down the acquisition.", [True, False, False, False, False], today))
assert low["score"] == 20 and not low["passed"]
hi = ok(call("submit_challenge", "ch-core-tokens", "Pricing test delegated this week; acquisition gets diligence and a board date; commissions wait.", [True, True, True, True, "yes"], today))
assert hi["score"] == 100 and hi["passed"] and not hi["module_completed"], "cards are not all learned yet"
for item in K.module_items("core-tokens"):
    last = ok(call("rate_item", item, True, today))
assert last["module_completed"] and last["module_title"]
assert T.module_progress.get(user=ana, module="core-tokens")["completed_at"] is not None
assert ana["xp"] > 0 and ana["streak"] == 1
assert call("get_me")["xp"] == ana["xp"]
d = call("get_dashboard", today)
assert d["modules_done"] == 1 and d["next"]["id"] == "core-output"
assert ok(call("get_module", "core-tokens"))["module"]["status"]["complete"]
assert ok(call("get_track", "core"))["track"]["status"]["modules_done"] == 1
assert call("get_dashboard", "1999-01-01")["me"]["xp"] == ana["xp"], "a silly client date falls back to UTC"
as_user(bob)
assert call("get_dashboard", today)["modules_done"] == 0, "progress is per person"

# ---------------------------------------------------------------------------------- exams + credentials
as_user(ana)
locked = ok(call("get_exam", "core"))
assert locked["state"] == "locked" and len(locked["missing"]) == 3
bad(call("get_exam", "nope"))
# complete every Foundations module the quick way (read + challenge + learn all)
for mid in K.TRACK_BY_ID["core"]["modules"]:
    ok(call("mark_read", mid, today))
    ok(call("submit_challenge", K.MODULES[mid]["challenge"]["id"], "A considered answer that covers the main points well.", [True] * 6, today))
    for item in K.module_items(mid):
        ok(call("rate_item", item, True, today))
ex = ok(call("get_exam", "core"))
assert ex["state"] == "ready" and len(ex["items"]) == K.EXAM_ITEMS and ex["capstone"]["criteria"] >= 4
assert ok(call("get_exam", "core"))["exam_id"] == ex["exam_id"], "an open exam is reused"
ratings = {i["id"]: True for i in ex["items"]}
as_user(bob)
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, True), "someone else's exam")
as_user(ana)
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, False), "honour code")
bad(call("submit_exam", ex["exam_id"], {}, "x" * 100, [True] * 5, True), "every item rated")
bad(call("submit_exam", ex["exam_id"], ratings, "short", [True] * 5, True), "scenario answer")
half = dict(ratings)
for k in list(half)[:4]:
    half[k] = False
res = ok(call("submit_exam", ex["exam_id"], half, "My plan for the first ninety days covers safety, guidance, the product line and the team." * 2, [True] * 5, True, today))
assert not res["passed"] and res["drill"] == 67 and res["code"] is None
bad(call("submit_exam", ex["exam_id"], ratings, "x" * 100, [True] * 5, True), "already submitted")
assert ok(call("get_exam", "core"))["state"] == "cooldown"
assert T.card_state.get(user=ana, item=list(half)[0])["box"] == 0, "missed exam items go back to box 0"
for r in T.exams.search(user=ana):  # pretend the cooldown has passed
    r["finished"] = r["finished"] - dt.timedelta(hours=1)
ex2 = ok(call("get_exam", "core"))
assert ex2["state"] == "ready" and ex2["exam_id"] != ex["exam_id"]
res = ok(call("submit_exam", ex2["exam_id"], {i["id"]: True for i in ex2["items"]}, "A complete answer to the capstone scenario with priorities and order." * 2, [True] * 5, True, today))
assert res["passed"] and res["code"].startswith("AIX-FND-") and res["fellow"] is None
assert ok(call("get_exam", "core"))["state"] == "certified"
mine = call("my_credentials")
assert len(mine["items"]) == 1 and mine["fellow"]["core"] and not mine["fellow"]["have"]
pub = call("get_credential", res["code"].lower())
assert pub["found"] and pub["holder"] == "Ana" and pub["status"] == "valid" and pub["mine"] and pub["modules"]
assert "email" not in pub
as_user(None)
assert call("get_credential", res["code"])["mine"] is False
# AI Architect: Foundations + three specialist certificates
for track in ("rag", "agt"):
    Ex = M["Exams"]
    Ex.issue(ana, track, 90)
assert Ex.maybe_fellow(ana) is None, "two specialist certificates are not enough"
Ex.issue(ana, "evl", 90)
assert Ex.maybe_fellow(ana) is not None and K.user_credentials(ana).get("fellow")
assert Ex.maybe_fellow(ana) is None, "only one fellowship"
# honour roll is opt-in
as_user(ana)
assert all(i["name"] != "Ana" for i in call("get_honour_roll")["items"])
me2 = ok(call("update_profile", "Ana Lima", "Backend engineer", True))["me"]
assert me2["title"] == "Backend engineer" and me2["honour_roll"]
# "Ana" could be the start of ana@example.com, so the name typed since is shown instead (Learning.holder_name)
assert any(i["name"] == "Ana Lima" for i in call("get_honour_roll")["items"])
# admin: list and revoke
as_user(ana)
assert denied("admin_credentials")
as_user(admin)
lst = call("admin_credentials", "ana")
assert lst["total"] >= 4 and lst["items"][0]["email"] == "ana@example.com"
ok(call("admin_set_revoked", res["code"], True))
assert call("get_credential", res["code"])["status"] == "revoked"
bad(call("admin_set_revoked", "nope", True))
ok(call("admin_set_revoked", res["code"], False))
ov = call("admin_overview")
assert ov["credentials"] >= 4 and ov["attempts"] >= 6 and ov["exams"] == 2 and ov["modules_done"] == 4


# ---------------------------------------------------------------------------------- library, labs, plans
LIB = M["content_library"]
assert len(LIB.RESOURCES) >= 60 and len(LIB.RES_BY_ID) == len(LIB.RESOURCES), "resource ids are unique"
assert all(r[3] in LIB.KINDS and r[4] in ("free", "paid") and r[5].startswith("https://") for r in LIB.RESOURCES)
valid_tracks = {t["id"] for t in K.TRACKS} | {"start"}
assert all(set(r[6]) <= valid_tracks for r in LIB.RESOURCES)
for t in K.TRACKS:
    assert any(t["id"] in r[6] for r in LIB.RESOURCES), "every program has reading: " + t["id"]
as_user(None)
lib = call("get_library")
assert lib["items"] and lib["saved"] == [] and not lib["signed_in"] and len(lib["tracks"]) == 9
as_user(ana)
assert ok(call("toggle_bookmark", "huyen-aie"))["saved"] is True
assert call("get_library")["saved"] == ["huyen-aie"]
assert ok(call("toggle_bookmark", "huyen-aie"))["saved"] is False
bad(call("toggle_bookmark", "nope"))
as_user(bob)
assert call("get_library")["saved"] == [], "reading lists are per person"

as_user(None)
labs = call("get_labs")
assert len(labs["labs"]) == 11 and all(x["best"] is None and x["module_title"] for x in labs["labs"])
assert ok(call("get_lab", "retrieval"))["lab"]["track"] == "rag"
bad(call("get_lab", "nope"))
as_user(ana)
xp0 = ana["xp"]
r = ok(call("save_lab_run", "retrieval", 100, {"bm25": True, "k": 60, "junk": {"nested": 1}}, today))
assert r["first"] and r["xp_gained"] == M["Labs"].LAB_XP and ana["xp"] == xp0 + M["Labs"].LAB_XP
assert T.lab_runs.search(user=ana)[0]["detail"] == {"bm25": True, "k": 60}, "only simple values are kept"
assert ok(call("save_lab_run", "retrieval", "250"))["first"] is False
assert max(x["score"] for x in T.lab_runs.search(user=ana)) == 100, "scores are capped at 100"
bad(call("save_lab_run", "nope", 100))
bad(call("save_lab_run", "cost", "lots"))
assert ok(call("get_lab", "retrieval"))["lab"]["best"] == 100

as_user(bob)
pl = call("get_plan")
assert pl["plan"] is None and pl["schedule"] is None and len(pl["options"]["backgrounds"]) == 5
bad(call("save_plan", "astronaut", 5, "job"))
bad(call("save_plan", "software", 7, "job"))
bad(call("save_plan", "software", 5, "fame"))
pl = ok(call("save_plan", "software", 5, "job", today))
sch = pl["schedule"]
assert pl["plan"]["goal"] == "job" and sch["total_steps"] == 36 + 9 and sch["done_steps"] == 0 and sch["weeks"][0]["current"]
assert sch["weeks"][0]["steps"][0]["id"] == "core-tokens" and sch["next"]["id"] == "core-tokens"
assert all(w["minutes"] <= 5 * 60 or len(w["steps"]) == 1 for w in sch["weeks"]), "weeks fit the hours"
assert sch["warmup"], "warm-up resources for the background"
slow = ok(call("save_plan", "software", 3, "job", today))["schedule"]
assert slow["total_weeks"] > sch["total_weeks"], "fewer hours = more weeks"
lead = ok(call("save_plan", "pm", 5, "lead", today))["schedule"]
order = [s["track_id"] for w in lead["weeks"] for s in w["steps"]]
assert order.index("evl") < order.index("rag"), "leads start with evaluation"
assert call("get_dashboard", today)["plan"]["week"]["n"] == 1
ok(call("restart_plan", today))
as_user(ana)
assert call("get_dashboard", today)["plan"] is None, "plans are per person"
bad(call("restart_plan", today), "no plan yet")
ok(call("save_plan", "data", 8, "ship", today))
done_plan = call("get_plan")["schedule"]
assert done_plan["done_steps"] >= 5, "progress already made counts (4 modules + the Foundations exam)"

# ---------------------------------------------------------------------------------- Privacy & Terms
if "legal_server" in M:
    as_user(ana)
    st = call("legal_state")
    assert st["signedIn"] and st["accepted_version"] is None
    ok(call("legal_accept", st["version"], "signup"))
    assert ana["legal_source"] == "signup" and call("legal_state")["accepted_version"] == st["version"]

# ---------------------------------------------------------------------------------- every callable is covered by a permission check
# A callable that changes data without require_user / a C.require_* check is a security hole. List the public ones here.
PUBLIC = {"log_client_error", "session_ping", "get_me", "submit_feedback", "legal_state", "legal_accept", "get_catalog", "get_track", "get_module", "get_cases",
          "get_case", "get_honour_roll", "get_credential", "get_library", "get_labs", "get_lab",
          "get_daily", "submit_daily", "lifetime_status", "lifetime_confirm",
          "get_interviews", "get_freshness", "get_month", "answer_month", "get_papers", "get_paper", "get_work", "recordings_page", "recordings_all", "recording_link", "principle_for", "principles_all",}
for name, (f, need) in sorted(anvil.server.CALLABLES.items()):
    if name in PUBLIC:
        continue
    assert need, "%s is callable by anyone: add require_user=True (or list it in PUBLIC in test_server.py)" % name

# ---------------------------------------------------------------------------------- sample answers only after writing
as_user(ana)
ch_id = K.MODULES["rag-chunk"]["challenge"]["id"]
got = ok(call("get_challenge", ch_id))
assert "model" not in got["challenge"] and "rubric" not in got["challenge"], "nothing to peek at before writing"
bad(call("reveal_challenge", ch_id, "too short"))
bad(call("reveal_challenge", "cap-core", "x" * 100), "capstones are only in exams")
assert ok(call("reveal_challenge", ch_id, "x" * 60))["rubric"] == K.CHALLENGES[ch_id]["rubric"]
cy = T.users.add_row(email="cy.secret@example.com", enabled=True)
as_user(cy)
for mid in K.TRACK_BY_ID["core"]["modules"]:
    ok(call("mark_read", mid, today))
    ok(call("submit_challenge", K.MODULES[mid]["challenge"]["id"], "A considered answer that covers the main points well.", [True] * 6, today))
    for item in K.module_items(mid):
        ok(call("rate_item", item, True, today))
ex = ok(call("get_exam", "core"))
flat = json.dumps(ex)
cap = K.TRACK_BY_ID["core"]["capstone"]
assert cap["model"][:60] not in flat and cap["rubric"][0] not in flat and ex["marking"] is None, "the exam page can't show the answer early"
bad(call("reveal_exam", ex["exam_id"], "short"))
as_user(ana)
bad(call("reveal_exam", ex["exam_id"], "x" * 100), "someone else's exam")
as_user(cy)
first_answer = "My first answer is the one that counts in this examination. " * 2
seen = ok(call("reveal_exam", ex["exam_id"], first_answer))
assert seen["model"] == cap["model"] and seen["answer"] == first_answer.strip()
assert ok(call("reveal_exam", ex["exam_id"], "A copy of the sample answer " * 5))["answer"] == first_answer.strip(), "no second try after seeing it"
again = ok(call("get_exam", "core"))
assert again["written"] == first_answer.strip() and again["marking"]["rubric"], "a reload picks up where it was"
res = ok(call("submit_exam", ex["exam_id"], {i["id"]: True for i in ex["items"]}, "A copy of the sample answer " * 5, [True] * 6, True, today))
assert res["passed"] and T.exams.get(user=cy, track="core")["detail"]["answer"] == first_answer.strip()

# ---------------------------------------------------------------------------------- names never come from an email address
as_user(None)
shown = call("get_credential", res["code"])
assert shown["holder"] == "AI Expert member" and "Cy" not in json.dumps(shown)
T.credentials.get(code=res["code"])["holder"] = "Cy.secret"      # what older certificates could carry
cy["honour_roll"] = True
assert call("get_credential", res["code"])["holder"] == "AI Expert member" and "Cy.secret" not in json.dumps(call("get_honour_roll"))
as_user(cy)
ok(call("update_profile", "Cyrille Example"))
assert call("get_credential", res["code"])["holder"] == "Cyrille Example"
T.credentials.get(code=res["code"])["holder"] = "Name At The Time"
assert call("get_credential", res["code"])["holder"] == "Name At The Time", "typed names stay as issued"

# ---------------------------------------------------------------------------------- interview rooms
I, Iv = M["content_interviews"], M["Interview"]
assert len(I.ROOMS) == 8 and len(I.FREE_ROOMS) == 2 and len(I.TOPICS) == 9
for r in I.ROOMS:
    assert set(r["facts"]) == set(I.TOPICS) and len(r["critical"]) == 4 and len(r["rubric"]) == 6 and len(r["model"]) >= 4, r["id"]
    assert all(set(v) == {"why", "twist", "look"} for v in r["critical"].values()), r["id"]
for t, (_n, question, _w) in I.TOPICS.items():
    assert t in Iv.match_topics(question), (t, Iv.match_topics(question))
for q, want in [("How many contracts are there?", "scale"), ("What happens if the answer is wrong?", "errors"), ("How often do the articles change?", "freshness"),
                ("Is there personal data in the emails?", "privacy"), ("Can it approve things on its own?", "actions"), ("How fast does the reply need to be?", "latency"),
                ("What's the budget?", "budget"), ("What format are the documents in?", "data"), ("What does success look like?", "goal")]:
    assert Iv.match_topics(q)[0] == want, (q, Iv.match_topics(q))
assert Iv.match_topics("Tell me about bananas") == []
as_user(None)
pub = call("get_interviews")
assert len(pub["rooms"]) == 8 and pub["mine"] == [] and all(r["open"] for r in pub["rooms"]), "nothing says paid while payments are off"
assert not any(r["model"][0][:50] in json.dumps(pub) for r in I.ROOMS)
as_user(ana)
bad(call("start_interview", "nope"))
iv = ok(call("start_interview", "broadband"))["interview"]
iid, room = iv["id"], I.ROOM_BY_ID["broadband"]


def hidden(d, *keys):
    """None of these parts of the room may be in what the page received."""
    s = json.dumps(d)
    parts = {"facts": [v for v in room["facts"].values()], "why": [c["why"] for c in room["critical"].values()],
             "look": [c["look"] for c in room["critical"].values()], "model": room["model"], "rubric": room["rubric"],
             "twist": [c["twist"] for c in room["critical"].values()]}
    return all(json.dumps(p)[1:-1] not in s for k in keys for p in parts[k])


assert iv["stage"] == "ask" and hidden(iv, "facts", "why", "look", "model", "rubric", "twist")
assert ok(call("start_interview", "broadband"))["resumed"] is True
unclear = ok(call("ask_interviewer", iid, "Tell me about bananas"))
assert unclear["unclear"] and len(unclear["topics"]) == 9
bad(call("ask_interviewer", iid, "Tell me about bananas", "nope"))
iv = ok(call("ask_interviewer", iid, "Tell me about bananas", "scale"))["interview"]
assert iv["log"][0]["hint"] and iv["log"][0]["a"] == [room["facts"]["scale"]] and iv["questions_left"] == 9
iv = ok(call("ask_interviewer", iid, "What happens when it is wrong?"))["interview"]
assert not iv["log"][1]["hint"] and room["facts"]["errors"] in iv["log"][1]["a"]
bad(call("submit_design", iid, "x" * 200), "questions first")
as_user(bob)
for fn, args in [("get_interview", (iid,)), ("ask_interviewer", (iid, "What is the goal here?")), ("end_questions", (iid,)), ("submit_design", (iid, "x" * 200)),
                 ("submit_reply", (iid, "x" * 200)), ("rate_interview", (iid, [True])), ("delete_interview", (iid,))]:
    bad(call(fn, *args), fn + ": someone else's interview")
as_user(ana)
iv = ok(call("end_questions", iid))["interview"]
assert iv["stage"] == "design" and hidden(iv, "why", "look", "model", "rubric", "twist")
bad(call("ask_interviewer", iid, "What is the goal here?"), "too late")
bad(call("submit_design", iid, "short"))
iv = ok(call("submit_design", iid, "I would use search over the articles and a person for contracts. " * 4))["interview"]
assert iv["stage"] == "twist" and iv["twist"] == room["critical"]["freshness"]["twist"], "the curveball is the first decisive topic nobody asked about"
assert hidden(iv, "why", "look", "model", "rubric")
bad(call("rate_interview", iid, [True] * 6), "reply first")
iv = ok(call("submit_reply", iid, "I would look up the outage before anything else, live."))["interview"]
assert iv["stage"] == "debrief" and iv["asked_well"] == 1 and iv["model"] == room["model"]
assert {c["topic"]: c["how"] for c in iv["critical"]} == {"Scale": "hint", "Cost of a mistake": "asked", "Change over time": "missed", "Privacy and access": "missed"}
done = ok(call("rate_interview", iid, [True, True, True, False, False, False], today))
assert done["interview"]["score"] == 50 and done["xp_gained"] == Iv.XP_FIRST and done["interview"]["stage"] == "done"
bad(call("rate_interview", iid, [True] * 6), "rated once")
assert call("get_interviews")["mine"][0]["asked_well"] == 1
for _ in range(10):
    iid2 = ok(call("start_interview", "contracts"))["interview"]["id"]
    ok(call("ask_interviewer", iid2, "What is the goal of this?"))
bad(call("ask_interviewer", iid2, "What is the goal of this?"), "ten questions at most")
ok(call("delete_interview", iid2))
bad(call("get_interview", iid2))

# ---------------------------------------------------------------------------------- saved systems: the server repeats the page's arithmetic
S = M["Systems"]
demo = S.compute({})
assert abs(demo["right"] - 0.69184) < 1e-6 and abs(demo["wrong"] - 0.20976) < 1e-6, demo   # .8*.94*.92 and (.8*.06+.2*.9)*.92, worked by hand
if shutil.which("node"):
    import random
    import subprocess
    rnd = random.Random(7)
    specs = [dict({k: rnd.random() < .5 for k in S.SWITCHES}, retries=rnd.randint(0, 5), volume=1000, **{k: round(rnd.random(), 3) for k in S.SHARES}) for _ in range(200)]
    js = ("global.window=global;global.document={createElement(){return{}}};const A=process.argv[1];require(A+'/ax-labs.js');require(A+'/ax-nd.js');"
          "let s='';process.stdin.on('data',d=>s+=d).on('end',()=>console.log(JSON.stringify(JSON.parse(s).map(x=>AX.sys.compute(x)))))")
    out = subprocess.run(["node", "-e", js, str(PROJECT / "theme" / "assets")], input=json.dumps(specs), capture_output=True, text=True)
    assert out.returncode == 0, out.stderr
    for sp, page in zip(specs, json.loads(out.stdout)):
        mine_ = S.compute(sp)
        assert all(abs(mine_[k] - page[k]) < 1e-5 for k in ("right", "wrong", "held", "recall")), (sp, mine_, page)
as_user(ana)
bad(call("save_system", "", {}))
bad(call("save_system", "Mine", "not a spec"))
one = ok(call("save_system", "Help desk", {"own": True, "recall": 0.7, "m": 9, "t": "x", "volume": -4, "extra": "<b>"}))["item"]
assert one["spec"]["m"] == 1.0 and one["spec"]["t"] == 0.08 and one["spec"]["volume"] == 1 and "extra" not in one["spec"]
ok(call("save_system", "Second", {}))
as_user(bob)
bad(call("save_system", "Steal", {}, one["id"]))
bad(call("delete_system", one["id"]))
as_user(ana)
assert ok(call("save_system", "Help desk 2", {}, one["id"]))["item"]["name"] == "Help desk 2" and len(ok(call("my_systems"))["items"]) == 2
ok(call("delete_system", one["id"]))

# ---- with payments on: two rooms and one system stay free
Lt = M["Lifetime"]
keep_gate, Lt.gate_on = Lt.gate_on, lambda s=None: True
try:
    as_user(None)
    assert sum(r["open"] for r in call("get_interviews")["rooms"]) == 2
    as_user(bob)
    assert sum(r["open"] for r in call("get_interviews")["rooms"]) == 2
    bad(call("start_interview", "clinic"), "a paid room")
    ok(call("start_interview", "contracts"))
    ok(call("save_system", "Free one", {}))
    bad(call("save_system", "Second", {}), "one is free")
    keep_early, Lt.early = Lt.early, lambda user: True      # an account from before payments keeps everything
    try:
        assert sum(r["open"] for r in call("get_interviews")["rooms"]) == 8
        ok(call("start_interview", "clinic"))
        ok(call("save_system", "Second", {}))
        assert ok(call("my_systems"))["limit"] == 30
    finally:
        Lt.early = keep_early
finally:
    Lt.gate_on = keep_gate

# ---------------------------------------------------------------------------------- labs and the freshness ledger
assert len(call("get_labs")["labs"]) == 11 and all(x["module"] in K.MODULES for x in M["Labs"].LABS)
assert ok(call("get_module", "ops-reliability"))["module"]["lab_title"] == "Build it, break it"
fr = call("get_freshness")
FR = M["content_freshness"]
urls = {s[1] for m in K.MODULES.values() for s in m["sources"]}
assert set(FR.UNREACHED) <= urls and set(FR.FACTS) | set(FR.AGES) | {c[1] for c in FR.CHANGES} <= set(K.MODULES)
assert sum(len(t["modules"]) for t in fr["tracks"]) == 36 and fr["sources"] == len(urls) and fr["opened"] == len(urls) - len(FR.UNREACHED)
for d in [FR.LINKS_OPENED] + list(FR.FACTS.values()) + [c[0] for c in FR.CHANGES]:
    assert dt.date.fromisoformat(d) <= dt.date.today()

# ---------------------------------------------------------------------------------- round 2: broken systems, reviews, workbench
import subprocess  # noqa: E402
import shutil as _sh  # noqa: E402
B, R, BN, PR = M["content_broken"], M["content_reviews"], M["Bench"], M["content_prices"]
eve = person("eve@example.com", "Eve Example")
as_user(None)
seen = json.dumps(ok(call("get_lab", "broken"))["data"])
assert not any(h["name"] in seen for x in B.LABS for h in x["hidden"]) and not any(c[3] in seen for x in B.LABS for c in x["causes"]), "hidden tests and answers stay here"
assert "rag-chunk" not in seen and "sec-trifecta" not in seen, "the lesson behind a broken system is a hint: only with the answer"
seen = json.dumps(ok(call("get_lab", "review"))["data"])
assert "agt-workflows" not in seen and "sec-injection" in seen, "only the open example names its lesson"
assert R.MARK.strip() not in seen and sum(x["why"][:40] in seen for x in R.REVIEWS) == 1, "only the open example carries its answer"
assert sum(bool(x.get("ok")) for x in R.REVIEWS) == 4 and all(R.lines(x)[1] or x.get("ok") for x in R.REVIEWS)
for fn, args in [("broken_hand_in", ("refunds", [], {})), ("broken_answer", ("refunds",)), ("review_answer", ("agent-loop", True)), ("my_eval_sets", ()), ("save_eval_set", ("x", {})),
                 ("my_projects", ()), ("start_project", ("Mine",)), ("save_project_stage", ("x", "idea", {}, 0)), ("publish_project", ("x", True)), ("my_team", ()), ("create_team", ("T",)),
                 ("join_team", ("x", True)), ("team_checkout", ()), ("get_check", ("evl-sets",)), ("answer_check", ("evl-sets", []))]:
    assert denied(fn, *args), fn + ": strangers are refused"
as_user(eve)
for lab in B.LABS:
    real = [c[0] for c in lab["causes"] if c[2]]
    r = ok(call("broken_hand_in", lab["id"], real[:1], lab["broken"], today))
    assert not r["solved"] and "debrief" not in r and r["found"] == 1 and r["hidden"], lab["id"]
    r = ok(call("broken_hand_in", lab["id"], real, M["Practice"].good_config(lab), today))
    assert r["solved"] and r["xp"] == 25 and r["debrief"]["lesson"], lab["id"]
    assert ok(call("broken_hand_in", lab["id"], real, M["Practice"].good_config(lab), today))["xp"] == 0, "XP once"
bad(call("broken_hand_in", "nope", ["x"], {}))
bad(call("broken_hand_in", "refunds", ["made up", 7, None], "junk"))
assert B.clean(B.LABS[0], {"top_k": True, "model": ["x"]}) == B.LABS[0]["broken"], "only listed values count"
as_user(ana)
assert ok(call("broken_answer", "refunds"))["config"]["versions"] == "current"
assert ok(call("broken_hand_in", "refunds", ["old", "one", "guess"], M["Practice"].good_config(B.LABS[0])))["xp"] == 0, "no XP after seeing the answer"
r = ok(call("review_answer", "agent-loop", False, 4, "limit", today))
assert r["read"]["id"] == "agt-workflows" and r["read"]["title"]
assert r["grade"]["score"] == 100 and r["xp"] == 5 and r["first"] == 100
assert ok(call("review_answer", "retry-backoff", False, 2, "limit"))["grade"]["score"] == 0 and ok(call("review_answer", "retry-backoff", True))["grade"]["score"] == 100
assert ok(call("review_answer", "agent-loop", False, 5, "limit"))["grade"]["score"] == 70
bad(call("review_answer", "agent-loop", "yes"))
bad(call("review_answer", "agent-loop", False, 10 ** 6, "nope"))
assert len(T.practice_runs.search(user=ana, kind="review", ref="agent-loop")) == 1, "one row for each exercise"

# kappa against examples worked out by hand
k = BN.rates(20, 15, 10, 5)     # 50 answers: agreement 0.70, chance (30*25 + 20*25) / 2500 = 0.50 -> 0.40
assert (k["agree"], k["kappa"], k["tpr"], k["tnr"]) == (0.7, 0.4, 0.8, 0.6), k
k = BN.rates(45, 25, 15, 15)    # 100 answers: agreement 0.70, chance (60*60 + 40*40) / 10000 = 0.52 -> 0.18 / 0.48
assert k["kappa"] == 0.375, k
assert BN.rates(0, 10, 0, 0)["kappa"] is None and BN.rates(3, 3, 0, 0)["kappa"] == 1 and BN.score([], BN.RULES)["kappa"] is None
sample = BN.score(BN.SAMPLE["items"], BN.SAMPLE["rules"])
assert (sample["tp"], sample["tn"], sample["fp"], sample["fn"]) == (1, 4, 1, 2)
junk = BN.clean({"rules": {"words": 501, "must": "x"}, "items": [{"q": "q" * 400, "a": "a" * 2000, "must": "m" * 300, "ok": "yes"}] * 61})
assert len(junk["items"]) == 60 and junk["rules"]["words"] == 500 and len(junk["items"][0]["a"]) == 1500 and junk["items"][0]["ok"] is None
sid = ok(call("save_eval_set", "First", BN.SAMPLE))["set"]["id"]
assert ok(call("save_eval_set", "First again", BN.SAMPLE, sid, 1))["set"]["rev"] == 2
assert bad(call("save_eval_set", "Old window", BN.SAMPLE, sid, 1))["conflict"] and ok(call("get_eval_set", sid))["set"]["name"] == "First again"
ok(call("save_eval_set", "Second", BN.SAMPLE))
ok(call("save_eval_set", "Third", BN.SAMPLE))
bad(call("save_eval_set", "", BN.SAMPLE))
bad(call("save_eval_set", "Empty", {"items": []}))
as_user(bob)
for fn, args in [("get_eval_set", (sid,)), ("save_eval_set", ("Mine now", BN.SAMPLE, sid, 2)), ("delete_eval_set", (sid,))]:
    bad(call(fn, *args), fn + ": someone else's set")

# the browser and the server work the same numbers out
if _sh.which("node"):
    flash = {"inp": 2, "read": 0.1, "write": 2.5, "out": 10, "batch": 0.5, "long": {"over": 1000, "inp": 4, "read": 0.2, "write": 5, "out": 15}}
    use = {"calls": 1000, "fixed": 600, "fresh": 400, "out": 100, "cache": True, "hit": 50, "batch": 50, "start": 0.5, "readTps": 1000, "writeTps": 50}
    given = {"labs": [dict(B.public(x), hidden=x["hidden"]) for x in B.LABS], "bench": [{"items": BN.SAMPLE["items"], "rules": dict(BN.RULES, words=w, source=s)} for w in (0, 12) for s in (False, True)],
             "cost": [{"model": flash, "use": use}, {"model": flash, "use": dict(use, fresh=401, cache=False, batch=0)}]}
    twin = json.loads(subprocess.run(["node", str(HERE / "twin.js")], input=json.dumps(given).encode(), capture_output=True, check=True).stdout)
    for lab in B.LABS:
        rows = twin[lab["id"]]
        assert rows and all(all(res) == bool(B.GOOD[lab["id"]](c)) for c, res in rows), lab["id"] + ": the page's simulation and GOOD disagree"
        broken = next(res for c, res in rows if c == lab["broken"])
        assert broken.count(False) >= 3 and any(broken), lab["id"]
        assert any(all(res[:len(lab["visible"])]) and not all(res) for _c, res in rows), lab["id"] + ": the hidden tests must catch something"
    for given_b, got in zip(given["bench"], twin["bench"]):
        mine = BN.score(given_b["items"], given_b["rules"])
        assert all(got[f] == mine[f] if mine[f] is None or f in ("n", "tp", "tn", "fp", "fn") else abs(got[f] - mine[f]) < 1e-5 for f in mine), (got, mine)
    # by hand: fixed 600 * (0.5 * 0.1 + 0.5 * 2.5) = 780, fresh 400 * 2 = 800, out 100 * 10 = 1000 -> 2580 / 1e6, * 0.75 for the batch half
    a, b = twin["cost"]
    assert abs(a["per"] - 0.001935) < 1e-9 and abs(a["month"] - 58.05) < 1e-6 and abs(a["wait"] - (0.5 + 0.7 + 2)) < 1e-9, a
    assert b["long"] and abs(b["per"] - (1001 * 4 + 100 * 15) / 1e6) < 1e-9, "one token over the line and the long prices count"
fresh_prices = PR.public(dt.date(2026, 12, 28))
assert not fresh_prices["stale"] and next(m for m in fresh_prices["models"] if m["id"] == "gemini-3-8-flash")["inp"] == 0.75
late = PR.public(dt.date(2027, 2, 12))
assert late["stale"] and late["age"] == 47 and next(m for m in late["models"] if m["id"] == "gemini-3-8-flash")["inp"] == 1.5, "announced prices start on their day"
assert all(m["url"].startswith("https://") and 0 < m["read"] < m["inp"] < m["out"] for m in PR.MODELS)

# ---------------------------------------------------------------------------------- the incident of the month, papers, freshness
MO = M["content_monthly"]
assert len(MO.MONTHS) == 12 and len({MO.for_month(2027, m)["id"] for m in range(1, 13)}) == 12
as_user(None)
mo = ok(call("get_month", None, today))
assert mo["item"]["current"] and len(mo["others"]) == 12 and "right" not in json.dumps(mo["item"]["steps"])
right = ok(call("answer_month", mo["item"]["id"], [0, 0, 0]))["right"]
assert ok(call("answer_month", mo["item"]["id"], right))["n"] == 3 and not T.practice_runs.search(kind="month"), "visitors leave nothing behind"
for junk in ([0, 0], [0, 0, 4], [0, 0, True], "abc", None):
    bad(call("answer_month", mo["item"]["id"], junk))
as_user(ana)
assert ok(call("answer_month", mo["item"]["id"], right, today))["xp"] == 10 and ok(call("get_month"))["mine"]["score"] == 100
assert call("get_dashboard", today)["month"]["score"] == 100
assert len(call("get_papers")["papers"]) == 9 and all(ok(call("get_paper", p["id"]))["paper"]["avoid"] for p in call("get_papers")["papers"])
bad(call("get_paper", ["x"]))
FR = M["content_freshness"]
q = FR.quarter(dt.date(2026, 12, 30))
assert q["current"] and q["changes"] == 12 and q["name"] == "October to December 2026"
q = FR.quarter(dt.date(2027, 2, 1))
assert not q["current"] and q["changes"] == 12, "an empty quarter shows the last one and says so"

# ---------------------------------------------------------------------------------- the plan follows the job, checks take modules off
PL = M["Plan"]
assert PL.order_of("software", "job")[:2] == ["core", "ops"] or PL.order_of("software", "job")[0] == "core"
assert PL.order_of("qa", "ship").index("evl") == 1 and PL.order_of("data", "job").index("adt") < PL.order_of("software", "job").index("adt")
assert all(sorted(PL.order_of(b, g)) == sorted(PL.ORDER[g]) for b in PL.BACKGROUNDS for g in PL.GOALS), "every program stays in every plan"
as_user(eve)
bad(call("answer_check", "evl-sets", [0] * 5), "a plan first")
ok(call("save_plan", "qa", 5, "job", today))
assert [c["id"] for c in call("get_plan")["checks"]] == PL.JOB_CHECKS["qa"]
quiz = ok(call("get_check", "evl-sets"))
assert len(quiz["questions"]) == 5 and all(len(x["options"]) == 4 for x in quiz["questions"])
key = PL._mixed("evl-sets")[1]
bad(call("answer_check", "evl-sets", key[:4]))
bad(call("answer_check", "nope", key))
two_right = [key[0], key[1]] + [(x + 1) % 4 for x in key[2:]]
r = ok(call("answer_check", "evl-sets", two_right))
assert not r["passed"] and r["n"] == 2 and r["schedule"]["total_steps"] == 45
bad(call("answer_check", "evl-sets", key), "one try a day")
r = ok(call("answer_check", "evl-errors", key and PL._mixed("evl-errors")[1]))
assert r["passed"] and r["schedule"]["total_steps"] == 43 and [x["id"] for x in r["schedule"]["skipped"]] == ["evl-errors"], "the module and that program's exam leave the plan"
assert ok(call("save_plan", "software", 8, "ship", today))["schedule"]["skipped"], "another job keeps what was shown"
assert ok(call("unskip_module", "evl-errors"))["schedule"]["total_steps"] == 45
bad(call("unskip_module", "evl-errors"))
for mid, qs in M["content_checks"].CHECKS.items():
    assert len(qs) == 5 and all(len({x[1]} | set(x[2])) == 4 for x in qs), mid

# ---------------------------------------------------------------------------------- projects
P2 = M["Projects"]
as_user(ana)
bad(call("start_project", "x"))
pid = ok(call("start_project", "Desk helper"))["id"]
bad(call("start_project", "Another"), "one is free") if M["Lifetime"].gate_on() else None
full = {s[0]: {f[0]: (f[3][0] if f[2] == "choice" else sid if f[2] == "set" else "" if f[0] == "link" else "A real answer.") for f in s[4]} for s in P2.STAGES}
bad(call("publish_project", pid, True), "nothing to publish yet")
assert ok(call("save_project_stage", pid, "idea", full["idea"], 0))["project"]["stages"]["idea"]["rev"] == 1
assert bad(call("save_project_stage", pid, "idea", {"problem": "An old window"}, 0))["conflict"], "the newer text stays"
for s in P2.NEEDED[1:]:
    r = ok(call("save_project_stage", pid, s, full[s], 0, today))
    assert r["xp"] == (P2.XP_RELEASE if s == "release" else 0)
assert r["project"]["numbers"]["judge"]["kappa"] == sample["kappa"] and r["project"]["next"] is None
bad(call("save_project_stage", pid, "release", {"decision": "Maybe"}, 1))
bad(call("save_project_stage", pid, "story", dict(full["story"], link="javascript:alert(1)"), 1))
bad(call("save_project_stage", pid, "nope", {}, 0))
r = ok(call("save_project_stage", pid, "idea", dict(full["idea"], problem="x" * 1501), 1))
assert len(r["project"]["stages"]["idea"]["text"]["problem"]) == 1500
ok(call("save_project_stage", pid, "scope", dict(full["scope"], does="Write to me: ana@example.com"), 1))
assert "email" in bad(call("publish_project", pid, True))["error"]
ok(call("save_project_stage", pid, "scope", full["scope"], 2))
code = ok(call("publish_project", pid, True))["project"]["code"]
bad(call("save_project_stage", pid, "idea", {}, 2), "a public page keeps its answers")
as_user(None)
page = ok(call("get_work", code))
assert page["author"] == "Ana Lima" and "@" not in json.dumps(page) and len(page["stages"]) == 7 and not page["mine"] and page["numbers"]["labelled"] == 8
assert ok(call("get_work", P2.DEMO_CODE))["sample"] and not P2._email_in({"a": json.dumps(P2.DEMO)})
for junk in ("nope", None, code + "0", ["x"]):
    bad(call("get_work", junk))
as_user(bob)
for fn, args in [("save_project_stage", (pid, "idea", {}, 2)), ("publish_project", (pid, False)), ("delete_project", (pid,))]:
    bad(call(fn, *args), fn + ": someone else's project")
assert denied("admin_close_project", pid, True) and denied("admin_projects") and denied("admin_team_packs") and denied("admin_team_pack_refunded", pid, True)
as_user(admin)
assert len(call("admin_projects")["items"]) == 1
ok(call("admin_close_project", pid, True))
as_user(ana)
bad(call("get_work", code))
bad(call("publish_project", pid, True), "closed by an admin")
as_user(admin)
ok(call("admin_close_project", pid, False))
as_user(ana)
assert ok(call("publish_project", pid, True))["project"]["code"] == code
ok(call("publish_project", pid, False))
bad(call("get_work", code))

# ---------------------------------------------------------------------------------- teams
TM = M["Team"]
as_user(ana)
ok(call("create_team", "Blue"))
bad(call("create_team", "Green"), "one team to manage")
tcode = ok(call("my_team"))["managed"]["code"]
bad(call("join_team", tcode, True), "your own team")
as_user(eve)
inv = ok(call("team_invite", tcode))
assert inv["manager"] == "Ana Lima" and inv["mine"] == ok(call("my_team"))["mine"]
bad(call("join_team", tcode, False), "nothing without agreeing")
bad(call("join_team", "0" * 16, True))
ok(call("join_team", tcode, True))
assert ok(call("my_team"))["joined"]["name"] == "Blue"
mine = ok(call("my_team"))["mine"]
as_user(ana)
team = ok(call("my_team"))["managed"]
assert team["people"][0]["topics"] == mine and team["averages"] is None, "the manager gets exactly what the person sees; no average of one"
flat = json.dumps(team)
assert "eve@" not in flat and "A real answer" not in flat and set(team["people"][0]) == {"id", "name", "topics"}
crowd = [person("m%d@example.com" % i) for i in range(4)]
for n, u in enumerate(crowd):
    as_user(u)
    (ok if n < 2 else bad)(call("join_team", tcode, True))
as_user(ana)
team = ok(call("my_team"))["managed"]
assert len(team["people"]) == 3 and team["people"][1]["name"] == "AI Expert member", "no name is made from an email address"
assert team["averages"] is None and TM.averages([mine] * 4) is None and len(TM.averages([mine] * 5)) == 9
bad(call("team_checkout"), "not on sale without a key")
assert [TM.level(p) for p in (0, 1, 39, 40, 79, 80, 100)] == ["Not started", "Gap", "Gap", "Building", "Building", "Strong", "Strong"]
as_user(bob)
bad(call("remove_from_team", team["people"][0]["id"]), "not your team")
bad(call("renew_team_link"))
as_user(ana)
ok(call("remove_from_team", team["people"][1]["id"]))
assert ok(call("renew_team_link"))["code"] != tcode
as_user(crowd[3])
bad(call("team_invite", tcode), "the old link is dead")
as_user(eve)
ok(call("leave_team"))
as_user(ana)
assert len(ok(call("my_team"))["managed"]["people"]) == 1

# the team pack: only a paid session for this team counts, and only once
anvil.secrets.SECRETS["stripe_secret_key"] = "sk_test_x"
tref = M["Lifetime"].user_ref(T.teams.get(owner=ana))
keep = M["Lifetime"]._stripe
answer = {"status": "complete", "payment_status": "paid", "currency": "usd", "amount_total": 29900, "payment_intent": "pi_1", "metadata": {"team_pack": tref}}
sent = {}


def fake(path, fields=None, method="POST"):
    sent[path] = dict(fields or [])
    return dict(answer, url="https://checkout.example/x")


M["Lifetime"]._stripe = fake
assert ok(call("team_checkout"))["url"].startswith("https://") and sent["checkout/sessions"]["line_items[0][price_data][unit_amount]"] == "29900"
for wrong in ({"payment_status": "unpaid"}, {"amount_total": 3900}, {"metadata": {"team_pack": "1_2"}}, {"metadata": {"lifetime": "1"}}, {"status": "open"}):
    keep_answer, answer = answer, dict(answer, **wrong)
    bad(call("team_confirm", "cs_test_1"), str(wrong))
    answer = keep_answer
bad(call("team_confirm", "../secret"))
ok(call("team_confirm", "cs_test_1"))
ok(call("team_confirm", "cs_test_1"))
assert len(T.team_purchases.search()) == 1 and ok(call("my_team"))["managed"]["seats"] == 30
as_user(admin)
ok(call("admin_team_pack_refunded", call("admin_team_packs")["items"][0]["id"], True))
as_user(ana)
assert ok(call("my_team"))["managed"]["seats"] == 3
M["Lifetime"]._stripe = keep
del anvil.secrets.SECRETS["stripe_secret_key"]
assert ok(call("close_team"))["kept"] is False and not T.team_members.search()

print("ALL OK (%d server functions)" % len(anvil.server.CALLABLES))
