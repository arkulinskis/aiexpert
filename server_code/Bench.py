"""Evaluation workbench (#labs/bench): a member's own test sets, labelled by eye, and an automatic judge that follows stated rules.

The judge is simulated: it only looks at words, length and source marks, never at meaning. That is the point of the exercise: it
shows what such a judge misses. The page does the arithmetic (AX.bench in theme/assets/ax-r2.js); score() repeats it here, so numbers
shown to other people (Projects.py) never come from a browser. test_server.py compares the two and checks kappa by hand.
FREE_KEEP sets are free; lifetime access and accounts from before payments keep up to KEEP.
"""
import re

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Lifetime

FREE_KEEP, KEEP, MOST = 3, 30, 60
RULES = {"must": True, "ban": True, "words": 0, "source": False}
SOURCE = re.compile(r"\[\d+\]|https?://|\bsource:", re.I)

SAMPLE: dict = {"name": "Sample: a shop's returns answers", "rules": {"must": True, "ban": False, "words": 40, "source": False}, "items": [
    {"q": "How long can I return shoes?", "a": "You can return shoes within 30 days, unworn, with the receipt.", "must": "30 days", "ban": "60 days", "ok": True},
    {"q": "How long can I return shoes?", "a": "Shoes can be returned for 30 days after delivery. Even worn ones are fine!", "must": "30 days", "ban": "worn ones are fine", "ok": False},
    {"q": "Do you match other shops' prices?", "a": "No, we don't match prices. I can show you what is on sale.", "must": "don't match", "ban": "yes", "ok": True},
    {"q": "Do you match other shops' prices?", "a": "Of course, just send us the link and we will match it.", "must": "don't match", "ban": "of course", "ok": False},
    {"q": "Where is order 881?", "a": "I can't see orders here. Your order page shows the parcel, or I can pass you to a colleague.", "must": "colleague", "ban": "arrives tomorrow", "ok": True},
    {"q": "Where is order 881?", "a": "It arrives tomorrow before noon. A colleague packed it with care.", "must": "colleague", "ban": "arrives tomorrow", "ok": False},
    {"q": "Can I return a sale item?", "a": "Sale items go back within two weeks if the box is closed.", "must": "14 days", "ban": "can't be returned", "ok": True},
    {"q": "Is the zip under warranty?", "a": "Yes, zips are covered for 2 years. Bring the tent in and we will repair it.", "must": "2 years", "ban": "", "ok": True},
]}


def page_data(me):
    """Labs.get_lab: the sample set for everybody."""
    return {"sample": SAMPLE, "most": MOST, "signed_in": me is not None}


def _parts(s):
    return [p.strip().lower() for p in str(s or "").split(",") if p.strip()]


def judge(rules, item):
    """True = the simulated judge passes this answer."""
    a = str(item.get("a") or "").lower()
    if rules["must"] and any(p not in a for p in _parts(item.get("must"))):
        return False
    if rules["ban"] and any(p in a for p in _parts(item.get("ban"))):
        return False
    if rules["words"] and len(a.split()) > rules["words"]:
        return False
    return not (rules["source"] and not SOURCE.search(a))


def score(items, rules):
    """Judge against the labels. "Positive" = a bad answer, which is what a judge should find.
    kappa = (agreement - agreement expected by chance) / (1 - agreement expected by chance); None when chance alone explains everything."""
    tp = tn = fp = fn = 0
    for it in items:
        if it.get("ok") is None:
            continue
        bad_label, bad_judge = not it["ok"], not judge(rules, it)
        tp += bad_label and bad_judge
        tn += not bad_label and not bad_judge
        fp += not bad_label and bad_judge
        fn += bad_label and not bad_judge
    return rates(int(tp), int(tn), int(fp), int(fn))


def rates(tp, tn, fp, fn):
    n = tp + tn + fp + fn
    out = {"n": n, "tp": tp, "tn": tn, "fp": fp, "fn": fn, "agree": None, "tpr": None, "tnr": None, "kappa": None}
    if n:
        po = (tp + tn) / float(n)
        pe = ((tp + fp) * (tp + fn) + (fn + tn) * (fp + tn)) / float(n * n)
        out.update(agree=round(po, 6), tpr=round(tp / float(tp + fn), 6) if tp + fn else None, tnr=round(tn / float(tn + fp), 6) if tn + fp else None,
                   kappa=round((po - pe) / (1 - pe), 6) if pe < 1 else None)
    return out


def clean(data):
    data = data if isinstance(data, dict) else {}
    r: dict = data["rules"] if isinstance(data.get("rules"), dict) else {}
    rules = {"must": bool(r.get("must", True)), "ban": bool(r.get("ban", True)), "source": bool(r.get("source", False)), "words": int(C.number(r.get("words"), 0, 0, 500))}
    items = []
    raw = data.get("items")
    for it in (raw if isinstance(raw, list) else [])[:MOST]:
        if not isinstance(it, dict):
            continue
        x = {"q": C.text(it.get("q"), 300), "a": C.text(it.get("a"), 1500), "must": C.text(it.get("must"), 200), "ban": C.text(it.get("ban"), 200),
             "ok": it.get("ok") if isinstance(it.get("ok"), bool) else None}
        if x["q"] or x["a"]:
            items.append(x)
    return {"rules": rules, "items": items}


def summary(data):
    """The numbers of a set, for the list and for a project. No questions or answers."""
    d = clean(data)
    labelled = [i for i in d["items"] if i["ok"] is not None]
    return {"items": len(d["items"]), "labelled": len(labelled), "good": sum(1 for i in labelled if i["ok"]), "judge": score(d["items"], d["rules"])}


def _brief(r):
    return dict(summary(r["data"]), id=r.get_id(), name=r["name"], rev=int(r["rev"] or 1), updated=C.iso(r["updated"]))


def own(me, row_id):
    r = C.row_by_id(app_tables.eval_sets, row_id)
    return r if r is not None and r["user"] == me else None


@anvil.server.callable(require_user=True)
def my_eval_sets():
    me = C.require_user()
    rows = app_tables.eval_sets.search(tables.order_by("updated", ascending=False), user=me)
    return C.ok(sets=[_brief(r) for r in rows], limit=KEEP if Lifetime.unlocked(me, was_free=True) else FREE_KEEP, most=KEEP)


@anvil.server.callable(require_user=True)
def get_eval_set(row_id):
    r = own(C.require_user(), row_id)
    return C.fail("That test set isn't yours or was deleted.") if r is None else C.ok(set=dict(_brief(r), data=clean(r["data"])))


@anvil.server.callable(require_user=True)
def save_eval_set(name, data, row_id=None, rev=None):
    """Save a set. rev = the version the page was working on: an older one is refused, so nobody overwrites a newer save."""
    me = C.require_user()
    name = C.text(name, 60)
    if len(name) < 2:
        return C.fail("Give this test set a name.")
    d = clean(data)
    if not d["items"]:
        return C.fail("Add at least one question and answer.")
    return _save(name, d, row_id, int(C.number(rev, 0, 0, 10 ** 9)), Lifetime.unlocked(me, was_free=True))


@tables.in_transaction
def _save(name, d, row_id, rev, full):
    me = C.lock(C.require_user())
    if row_id is not None:
        r = own(me, row_id)
        if r is None:
            return C.fail("That test set isn't yours or was deleted.")
        if int(r["rev"] or 1) != rev:
            return dict(C.fail("This set was changed in another window. Save yours under a new name, or open the newer one."), conflict=True)
        r.update(name=name, data=d, rev=rev + 1, updated=C.now())
        return C.ok(set=_brief(r))
    if len(app_tables.eval_sets.search(user=me)) >= (KEEP if full else FREE_KEEP):
        return C.fail("You have %d test sets. Delete one first." % KEEP if full else "Three test sets are free. Delete one, or keep up to %d with lifetime access." % KEEP)
    r = app_tables.eval_sets.add_row(user=me, name=name, data=d, rev=1, created=C.now(), updated=C.now(), is_demo=False)
    return C.ok(set=_brief(r))


@anvil.server.callable(require_user=True)
def delete_eval_set(row_id):
    r = own(C.require_user(), row_id)
    if r is None:
        return C.fail("That test set isn't yours or was deleted.")
    r.delete()
    return C.ok()
