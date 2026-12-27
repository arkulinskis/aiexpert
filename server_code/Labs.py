"""Labs: hands-on simulators that run in the browser (theme/assets/ax-labs.js). The server lists them and records runs.

A lab run is saved when the learner reaches the lab's goal (the engine decides; score 0-100). The first completed run
of each lab gives LAB_XP. Labs work for visitors too; only members' runs are saved.
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Bench
from . import Curriculum as K
from . import Learning as L
from . import Practice
from . import content_prices as PR

LAB_XP = 15

LABS = [
    {"id": "broken", "title": "Broken systems", "module": "ops-reliability", "fig": "agents", "minutes": 15,
     "blurb": "Five failing assistants, each with a complaint, logs and settings. Find what really causes it, repair it, and pass tests you haven't seen.",
     "goal": "Repair one system: name its real causes and pass the hidden tests."},
    {"id": "review", "title": "Code review", "module": "sec-injection", "fig": "security", "minutes": 3,
     "blurb": "Short pull requests for AI features. Approve them, or point at the line and say what is wrong. Some are fine.",
     "goal": "Judge five pull requests right, with the line and the reason."},
    {"id": "bench", "title": "Evaluation workbench", "module": "evl-judge", "fig": "evals", "minutes": 15,
     "blurb": "Write your own test set, label the answers by eye, and see how far a simple automatic judge agrees with you.",
     "goal": "Label at least eight answers and read where the judge and you differ."},
    {"id": "system", "title": "Build it, break it", "module": "ops-reliability", "fig": "architect", "minutes": 12,
     "blurb": "One question travels through search, ranking, the model, a lookup and a check. Switch parts off, raise the failure rates and see where wrong answers start.",
     "goal": "At most 2 wrong and at least 85 right in 100, without making the model better than 6% wrong."},
    {"id": "cost", "title": "Cost and speed sandbox", "module": "core-tokens", "fig": "tokens", "minutes": 8,
     "blurb": "Bring a sample feature under its budget with caching, batching, shorter answers and routing. Then work out your own feature with dated list prices or your own.",
     "goal": "Bring the sample feature under its monthly budget without cutting traffic."},
    {"id": "chunk", "title": "Chunking workbench", "module": "rag-chunk", "fig": "rag", "minutes": 8,
     "blurb": "Split a real-looking policy document by size or by structure, add context headers, and see which chunks still make sense alone.",
     "goal": "Find settings where every chunk answering the test questions carries its section context."},
    {"id": "retrieval", "title": "Hybrid retrieval lab", "module": "rag-hybrid", "fig": "rag", "minutes": 12,
     "blurb": "Run 10 test queries against a small corpus with keyword search, vector-style search, RRF fusion and a reranker. Watch recall@3 and MRR change.",
     "goal": "Reach recall@3 of at least 90% on the test queries."},
    {"id": "judge", "title": "Judge calibration lab", "module": "evl-judge", "fig": "evals", "minutes": 10,
     "blurb": "Label 16 answers yourself, compare with an LLM judge's verdicts, and compute true positive rate, true negative rate and Cohen's kappa.",
     "goal": "Label every answer and read the judge's real error rates."},
    {"id": "traces", "title": "Error analysis lab", "module": "evl-errors", "fig": "evals", "minutes": 12,
     "blurb": "Read 20 traces from a fictional rental-viewing assistant, tag the first failure in each, compare your counts with an expert's, then choose the first two evals to build.",
     "goal": "Tag the first failure in all 20 traces, then pick the two evals to build first."},
    {"id": "agent", "title": "Agent reliability lab", "module": "agt-workflows", "fig": "agents", "minutes": 10,
     "blurb": "Many small steps, each nearly always right. Work out how often the whole task succeeds, then add checks, retries and a reviewer.",
     "goal": "At least 95% right and at most 2% wrong and unnoticed, with a person reading no more than half."},
    {"id": "perms", "title": "Agent permissions lab", "module": "sec-trifecta", "fig": "security", "minutes": 10,
     "blurb": "Three jobs, seven tools, two sessions. Hand out the fewest rights that still get the work done, and keep private data away from strangers' text and a way out.",
     "goal": "All three jobs work, no session is exposed, and nobody approves anything needlessly."},
]
LAB_BY_ID = {x["id"]: x for x in LABS}


def lab_public(x):
    m = K.MODULES.get(x["module"])
    return dict(x, module_title=m["title"] if m else "", track=m["track"] if m else "",
                track_title=K.TRACK_BY_ID[m["track"]]["title"] if m else "")


@anvil.server.callable
def get_labs():
    me = C.me()
    best = {}
    if me is not None:
        for r in app_tables.lab_runs.search(user=me):
            best[r["lab"]] = max(best.get(r["lab"], 0), int(r["score"] or 0))
    out = []
    for x in LABS:
        d = lab_public(x)
        d["best"] = best.get(x["id"]) if me is not None else None
        out.append(d)
    return {"labs": out, "signed_in": me is not None}


@anvil.server.callable
def get_lab(lab_id):
    x = LAB_BY_ID.get(lab_id)
    if x is None:
        return C.fail("That lab doesn't exist.")
    me = C.me()
    d = lab_public(x)
    d["best"] = None
    if me is not None:
        scores = [int(r["score"] or 0) for r in app_tables.lab_runs.search(user=me, lab=lab_id)]
        d["best"] = max(scores) if scores else None
    others = [lab_public(y) for y in LABS if y["id"] != lab_id]
    data = Bench.page_data(me) if lab_id == "bench" else {"prices": PR.public()} if lab_id == "cost" else Practice.lab_data(lab_id, me)
    return C.ok(lab=d, others=others, signed_in=me is not None, data=data)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def save_lab_run(lab_id, score, detail=None, client_day=None):
    me = C.lock(C.require_user())
    if lab_id not in LAB_BY_ID:
        return C.fail("That lab doesn't exist.")
    try:
        score = max(0, min(100, int(score)))
    except (TypeError, ValueError):
        return C.fail("The lab score must be a number.")
    if C.rate_limited("lab", 60, 3600):
        return C.fail("That's a lot of lab runs in one hour. Take a short break.")
    clean: dict = {}
    if isinstance(detail, dict):
        for k, v in list(detail.items())[:12]:
            if isinstance(v, (int, float, bool)):
                clean[str(k)[:40]] = v
            elif isinstance(v, str):
                clean[str(k)[:40]] = v[:200]
    first = len(app_tables.lab_runs.search(user=me, lab=lab_id)) == 0
    app_tables.lab_runs.add_row(user=me, lab=lab_id, score=score, detail=clean, created=C.now(), is_demo=False)
    gained = LAB_XP if first else 2
    L.add_xp(me, gained, L.today(client_day))
    return C.ok(first=first, xp_gained=gained, xp=me["xp"])
