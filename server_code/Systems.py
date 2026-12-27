"""Saved systems: a member's own numbers in the "Build it, break it" lab (#labs/system), kept so they can be compared.

The page does the arithmetic (AX.sys in theme/assets/ax-nd.js). This file repeats it, so a saved result is worked out
here and never taken from the browser, and the tests compare the two. Formula and assumptions: header of ax-nd.js.
FREE_KEEP system is free; lifetime access and accounts from before payments keep up to KEEP.
"""
import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Lifetime

FREE_KEEP, KEEP = 1, 30
# recall@3 of the retrieval lab's ten questions for (keyword, meaning, rerank): measured by AX.labTest.retrieve
RECALL = {(False, False, False): 0.0, (False, False, True): 0.0, (True, False, False): 0.5, (True, False, True): 0.5,
          (False, True, False): 0.8, (False, True, True): 0.8, (True, True, False): 0.9, (True, True, True): 1.0}
SHARES = {"recall": 0.8, "m": 0.06, "a": 0.1, "t": 0.08, "c": 0.7, "f": 0.03}
SWITCHES = {"bm25": False, "dense": True, "rerank": False, "own": False, "tool": True, "check": False}


def _num(v, default, lo, hi):
    try:
        x = float(v)
    except (TypeError, ValueError):
        return default
    return max(lo, min(hi, x)) if x == x else default


def clean(spec):
    spec = spec if isinstance(spec, dict) else {}
    out: dict = {k: bool(spec.get(k, d)) for k, d in SWITCHES.items()}
    out.update({k: round(_num(spec.get(k), d, 0.0, 1.0), 4) for k, d in SHARES.items()})
    out["retries"] = int(round(_num(spec.get("retries"), 0, 0, 5)))
    out["volume"] = int(round(_num(spec.get("volume"), 2000, 1, 10000000)))
    return out


def compute(spec):
    s = clean(spec)
    found = s["recall"] if s["own"] else RECALL[(s["bm25"], s["dense"], s["rerank"])]
    works = 1 - s["t"] ** (s["retries"] + 1) if s["tool"] else 1.0
    caught, alarm = (s["c"], s["f"]) if s["check"] else (0.0, 0.0)
    right = found * (1 - s["m"]) * works * (1 - alarm)
    search = (1 - found) * (1 - s["a"]) * works * (1 - caught)
    model = found * s["m"] * works * (1 - caught)
    return {"right": round(right, 6), "wrong": round(search + model, 6), "wrong_search": round(search, 6), "wrong_model": round(model, 6),
            "held": round(1 - right - search - model, 6), "recall": found, "wrong_per_day": round((search + model) * s["volume"], 2)}


def _public(r):
    s = clean(r["spec"])
    return {"id": r.get_id(), "name": r["name"], "spec": s, "result": compute(s), "updated": C.iso(r["updated"])}


@anvil.server.callable(require_user=True)
def my_systems():
    me = C.require_user()
    rows = app_tables.system_designs.search(tables.order_by("updated", ascending=False), user=me)
    return C.ok(items=[_public(r) for r in rows], limit=KEEP if Lifetime.unlocked(me, was_free=True) else FREE_KEEP, most=KEEP)


@anvil.server.callable(require_user=True)
def save_system(name, spec, row_id=None):
    """Keep these numbers under a name; row_id replaces one of the member's own."""
    me = C.require_user()
    name = C.text(name, 60)
    if len(name) < 2:
        return C.fail("Give this system a name.")
    if not isinstance(spec, dict):
        return C.fail("There is nothing to save yet.")
    return _save(name, clean(spec), row_id, Lifetime.unlocked(me, was_free=True))


@tables.in_transaction
def _save(name, s, row_id, full):
    me = C.lock(C.require_user())
    if row_id is not None:
        r = C.row_by_id(app_tables.system_designs, row_id)
        if r is None or r["user"] != me:
            return C.fail("That saved system isn't yours or was deleted.")
        r.update(name=name, spec=s, updated=C.now())
        return C.ok(item=_public(r))
    have = len(app_tables.system_designs.search(user=me))
    if have >= (KEEP if full else FREE_KEEP):
        return C.fail("You have %d saved systems. Delete one first." % KEEP if full else
                      "One saved system is free. Update it, or keep up to %d with lifetime access." % KEEP)
    r = app_tables.system_designs.add_row(user=me, name=name, spec=s, created=C.now(), updated=C.now(), is_demo=False)
    return C.ok(item=_public(r))


@anvil.server.callable(require_user=True)
def delete_system(row_id):
    me = C.require_user()
    r = C.row_by_id(app_tables.system_designs, row_id)
    if r is None or r["user"] != me:
        return C.fail("That saved system isn't yours or was deleted.")
    r.delete()
    return C.ok()
