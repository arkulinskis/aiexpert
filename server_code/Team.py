"""Your team (#team): a manager sees strengths and gaps by topic, for people who agreed to it.

What is shared, and nothing else: the typed name, and for each of the nine topics how much of it is done (report()). Never answers,
scores of single exercises, dates or email addresses. report() is the ONE function behind three screens: the preview somebody sees
before agreeing, their own team page, and the manager's page, so a person always sees exactly what the manager sees.
Averages only from GROUP people. Everybody can leave at any time, and from that moment nothing is shared.
A person is in one team at most and manages one at most. FREE_SEATS people are free; a paid team pack (one payment, one team) gives PACK_SEATS.
Without a Stripe key the pack isn't offered and teams stay at FREE_SEATS.
"""
import re
import secrets

import anvil.server
import anvil.tables as tables
from anvil.tables import app_tables

from . import common as C
from . import Curriculum as K
from . import Lifetime
from . import Practice
from . import content_broken as B
from . import content_reviews as R

FREE_SEATS, PACK_SEATS, PACK_PRICE, GROUP = 3, 30, 299, 5
LEVELS = [(80, "Strong"), (40, "Building"), (1, "Gap"), (0, "Not started")]
# exercises with an answer key, per topic: they count as practice
EXERCISES: dict = {}
for _x in B.LABS:
    EXERCISES.setdefault(_x["track"], []).append(("broken", _x["id"]))
for _x in R.REVIEWS:
    EXERCISES.setdefault(K.MODULES[_x["module"]]["track"], []).append(("review", _x["id"]))


def level(pct):
    return next(name for least, name in LEVELS if pct >= least)


def report(user):
    """[{topic, pct, level, learned %, modules done/of, practice done/of}] for one person: the only thing a manager ever gets.
    pct is the average of: drills learned, modules finished, and exercises solved (where the topic has some)."""
    states, prog, got = K.user_states(user), K.user_progress(user), Practice.mine(user)
    out = []
    for t in K.TRACKS:
        st = [K.module_status(m, states, prog) for m in t["modules"]]
        learned = sum(s["learned"] for s in st) / float(sum(s["total"] for s in st))
        done = sum(1 for s in st if s["complete"])
        ex = EXERCISES.get(t["id"], [])
        solved = sum(1 for k in ex if (got.get(k) or {}).get("score", 0) >= 70 and not (got.get(k) or {}).get("gave_up"))
        parts = [learned, done / float(len(st))] + ([solved / float(len(ex))] if ex else [])
        pct = int(round(100 * sum(parts) / len(parts)))
        pct = max(pct, 1) if learned or done or solved else 0
        out.append({"id": t["id"], "title": t["title"], "pct": pct, "level": level(pct), "learned": int(round(100 * learned)), "done": done, "of": len(st), "solved": solved, "exercises": len(ex)})
    return out


def averages(reports):
    """Per topic over everybody, or None for a group that is too small to be an average."""
    if len(reports) < GROUP:
        return None
    out = []
    for i, t in enumerate(K.TRACKS):
        pct = int(round(sum(r[i]["pct"] for r in reports) / float(len(reports))))
        out.append({"id": t["id"], "title": t["title"], "pct": pct, "level": level(pct), "gaps": sum(1 for r in reports if r[i]["pct"] < 40)})
    return out


def _paid(team):
    return any(r["status"] == "paid" for r in app_tables.team_purchases.search(team=team))


def seats(team):
    return PACK_SEATS if _paid(team) else FREE_SEATS


def _members(team):
    return [r for r in app_tables.team_members.search(tables.order_by("joined"), team=team) if C.live_user(r["user"]) is not None]


def _show(name):
    return name or C.NO_NAME


@anvil.server.callable(require_user=True)
def my_team():
    """The team I manage, the team I am in, and what would be shared about me."""
    me = C.require_user()
    own = app_tables.teams.get(owner=me)
    row = app_tables.team_members.get(user=me)
    out = {"managed": None, "joined": None, "mine": report(me), "name": C.typed_name(me), "free": FREE_SEATS, "group": GROUP,
           "pack": {"on": bool(Lifetime.stripe_key()), "price": PACK_PRICE, "seats": PACK_SEATS}}
    if own is not None:
        people = [{"id": r.get_id(), "name": _show(C.typed_name(r["user"])), "topics": report(r["user"])} for r in _members(own)]
        out["managed"] = {"name": own["name"], "code": own["code"], "people": people, "seats": seats(own), "paid": _paid(own), "averages": averages([p["topics"] for p in people])}
    if row is not None and row["team"] is not None:
        boss = C.live_user(row["team"]["owner"])
        out["joined"] = {"name": row["team"]["name"], "manager": _show(C.typed_name(boss)), "since": C.iso(row["joined"])}
    return C.ok(**out)


@anvil.server.callable(require_user=True)
@tables.in_transaction
def create_team(name):
    me = C.lock(C.require_user())
    name = C.text(name, 60)
    if len(name) < 2:
        return C.fail("Give the team a name.")
    if not C.typed_name(me):
        return C.fail("Add your name in your profile first, so people know who invites them.")
    if app_tables.teams.get(owner=me) is not None:
        return C.fail("You already manage a team. Close it first to start another one.")
    app_tables.teams.add_row(name=name, code=secrets.token_hex(8), owner=me, created=C.now(), is_demo=False)
    return C.ok()


def _by_code(code):
    return app_tables.teams.get(code=code) if isinstance(code, str) and re.fullmatch(r"[0-9a-f]{16}", code) else None


@anvil.server.callable(require_user=True)
def team_invite(code):
    """What an invited person reads before agreeing: who invites them, and exactly what would be shared."""
    me = C.require_user()
    t = _by_code(code)
    boss = C.live_user(t["owner"]) if t is not None else None
    if t is None or boss is None:
        return C.fail("This invitation doesn't work any more. Ask for a new link.")
    row = app_tables.team_members.get(user=me)
    return C.ok(team=t["name"], manager=_show(C.typed_name(boss)), own=boss == me, already=row is not None and row["team"] == t, other=row is not None and row["team"] != t,
                name=_show(C.typed_name(me)), mine=report(me), full=len(_members(t)) >= seats(t))


@anvil.server.callable(require_user=True)
@tables.in_transaction
def join_team(code, agree):
    me = C.require_user()
    t = _by_code(code)
    if t is None:
        return C.fail("This invitation doesn't work any more. Ask for a new link.")
    if agree is not True:
        return C.fail("Tick the box first. Nothing is shared without it.")
    # the manager's row is the lock for the seats, the person's own row for "one team at a time"
    boss = C.live_user(t["owner"])
    if boss is None:
        return C.fail("This team was closed.")
    if boss == me:
        return C.fail("This is your own team. Send the link to the people in it.")
    C.lock(me)
    t["seats_checked"] = C.now()
    row = app_tables.team_members.get(user=me)
    if row is not None:
        return C.ok() if row["team"] == t else C.fail("You are in another team. Leave it first.")
    if len(_members(t)) >= seats(t):
        return C.fail("This team is full. Its manager can make room.")
    app_tables.team_members.add_row(team=t, user=me, joined=C.now(), is_demo=False)
    return C.ok()


@anvil.server.callable(require_user=True)
@tables.in_transaction
def leave_team():
    me = C.lock(C.require_user())
    for r in app_tables.team_members.search(user=me):
        r.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
@tables.in_transaction
def remove_from_team(member_id):
    me = C.lock(C.require_user())
    r = C.row_by_id(app_tables.team_members, member_id)
    if r is None or r["team"] is None or r["team"]["owner"] != me:
        return C.fail("That person isn't in your team.")
    r.delete()
    return C.ok()


@anvil.server.callable(require_user=True)
@tables.in_transaction
def renew_team_link():
    """A new invitation address; the old one stops working. People already in the team stay."""
    me = C.lock(C.require_user())
    t = app_tables.teams.get(owner=me)
    if t is None:
        return C.fail("You don't manage a team.")
    t["code"] = secrets.token_hex(8)
    return C.ok(code=t["code"])


@anvil.server.callable(require_user=True)
@tables.in_transaction
def close_team():
    """Ends the team for everybody. A paid team can't be closed by accident: its pack belongs to it."""
    me = C.lock(C.require_user())
    t = app_tables.teams.get(owner=me)
    if t is None:
        return C.fail("You don't manage a team.")
    for r in app_tables.team_members.search(team=t):
        r.delete()
    if _paid(t):
        return C.ok(kept=True)   # the pack stays with the (now empty) team
    t.delete()
    return C.ok(kept=False)


# ------------------------------------------------------------------------------------------- the team pack (one payment)
@anvil.server.callable(require_user=True)
def team_checkout():
    me = C.require_user()
    t = app_tables.teams.get(owner=me)
    if t is None:
        return C.fail("Make a team first.")
    if not Lifetime.stripe_key():
        return C.fail("The team pack isn't on sale yet.")
    if _paid(t):
        return C.fail("This team already has the pack.")
    origin = (anvil.server.get_app_origin() or "").rstrip("/")
    ref = Lifetime.user_ref(t)
    try:
        r = Lifetime._stripe("checkout/sessions", [
            ("mode", "payment"), ("success_url", origin + "/#team/paid/{CHECKOUT_SESSION_ID}"), ("cancel_url", origin + "/#team"),
            ("client_reference_id", Lifetime.user_ref(me)), ("customer_email", me["email"] or ""), ("payment_method_types[0]", "card"),
            ("line_items[0][quantity]", "1"), ("line_items[0][price_data][currency]", "usd"), ("line_items[0][price_data][unit_amount]", str(PACK_PRICE * 100)),
            ("line_items[0][price_data][product_data][name]", "AI Expert: team pack"),
            ("line_items[0][price_data][product_data][description]", "One payment, one team, up to %d people." % PACK_SEATS),
            ("payment_intent_data[description]", "AI Expert team pack"), ("payment_intent_data[metadata][team_pack]", ref), ("metadata[team_pack]", ref)])
    except Exception as e:
        print("Team checkout failed: %r" % (e,))
        return C.fail("We couldn't reach the payment page. Please try again in a minute.")
    url = str(r.get("url") or "") if isinstance(r, dict) else ""
    return C.ok(url=url) if url.startswith("https://") else C.fail("We couldn't reach the payment page.")


@anvil.server.callable(require_user=True)
def team_confirm(session_id):
    """Back from Stripe: look the payment up at Stripe itself, check that it is for this person's team and fully paid, and keep it once."""
    me = C.require_user()
    sid = C.text(session_id, 120)
    if not re.fullmatch(r"cs_(live|test)_\w+", sid) or not Lifetime.stripe_key():
        return C.fail("That payment link isn't valid.")
    try:
        s = Lifetime._stripe("checkout/sessions/" + sid, method="GET")
    except Exception as e:
        print("Team confirm failed: %r" % (e,))
        return C.fail("We couldn't check the payment yet. Refresh in a minute.")
    t = app_tables.teams.get(owner=me)
    if t is None or (s.get("metadata") or {}).get("team_pack") != Lifetime.user_ref(t):
        return C.fail("That payment belongs to another team.")
    if s.get("status") != "complete" or s.get("payment_status") != "paid" or s.get("currency") != "usd" or C.number(s.get("amount_total"), 0, 0, 10 ** 7) < PACK_PRICE * 100:
        return C.fail("Stripe hasn't confirmed this payment. If you were charged, it will show up soon.")
    return _keep_pack(sid, C.text(s.get("payment_intent"), 120), int(s["amount_total"]))


@tables.in_transaction
def _keep_pack(sid, intent, amount):
    me = C.lock(C.require_user())
    t = app_tables.teams.get(owner=me)
    if t is None:
        return C.fail("Make a team first.")
    if app_tables.team_purchases.get(session=sid) is None:
        app_tables.team_purchases.add_row(user=me, team=t, status="paid", amount=amount, currency="USD", session=sid, payment_intent=intent, created=C.now(), updated=C.now())
    return C.ok()


@anvil.server.callable(require_user=True)
def admin_team_packs():
    C.require_admin()
    rows = app_tables.team_purchases.search(tables.order_by("created", ascending=False))
    return {"items": [{"id": r.get_id(), "team": r["team"]["name"] if r["team"] is not None else "(closed team)", "who": C.name_of(C.live_user(r["user"])), "status": r["status"],
                       "amount": (r["amount"] or 0) / 100.0, "created": C.iso(r["created"]), "payment_intent": r["payment_intent"] or ""} for r in rows[:200]]}


@anvil.server.callable(require_user=True)
@tables.in_transaction
def admin_team_pack_refunded(row_id, refunded):
    """After a refund in the Stripe dashboard: take the pack back (the team keeps its people, but nobody new can join above the free seats)."""
    C.require_admin()
    r = C.row_by_id(app_tables.team_purchases, row_id)
    if r is None:
        return C.fail("That purchase doesn't exist.")
    r.update(status="refunded" if refunded else "paid", updated=C.now())
    return C.ok()
