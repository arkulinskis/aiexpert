"""Model prices for the cost sandbox (#labs/cost). The ONLY place in the app with vendor prices; lessons never quote them.

Rules: every row was read on the provider's own price page on CHECKED (US dollars per million tokens, standard speed, pay as you go).
Read the pages again before you move CHECKED. After STALE_DAYS the sandbox says the list is old, by the server's date.
    read   price of input tokens found in the cache      write   price of storing them (None: same as normal input)
    batch  what the batch service takes off               long    other prices once the prompt is longer than `over`
    later  announced change: from that day the new numbers are used by themselves
"""
import datetime as dt

CHECKED = "2026-12-27"
STALE_DAYS = 45
ANTHROPIC = "https://platform.claude.com/docs/en/about-claude/pricing"
OPENAI = "https://developers.openai.com/api/docs/pricing"
GOOGLE = "https://aistudio.google.com/docs/pricing"

MODELS: list = [
    {"id": "opus-5-6", "by": "Anthropic", "name": "Claude Opus 5.6", "inp": 4, "read": 0.2, "write": 5, "out": 20, "batch": 0.5, "url": ANTHROPIC},
    {"id": "sonnet-5-6", "by": "Anthropic", "name": "Claude Sonnet 5.6", "inp": 2, "read": 0.1, "write": 2.5, "out": 10, "batch": 0.5, "url": ANTHROPIC},
    {"id": "haiku-5-5", "by": "Anthropic", "name": "Claude Haiku 5.5", "inp": 0.1, "read": 0.01, "write": 0.125, "out": 0.5, "batch": 0.5, "url": ANTHROPIC,
     "long": {"over": 100000, "inp": 0.5, "read": 0.05, "write": 0.625, "out": 2.5}},
    {"id": "gpt-6-3-astra", "by": "OpenAI", "name": "gpt-6.3-astra", "inp": 8, "read": 0.4, "write": 10, "out": 40, "batch": 0.5, "url": OPENAI,
     "long": {"over": 272000, "inp": 16, "read": 0.8, "write": 20, "out": 60}},
    {"id": "gpt-6-2-sol", "by": "OpenAI", "name": "gpt-6.2-sol", "inp": 2, "read": 0.1, "write": 2.5, "out": 10, "batch": 0.5, "url": OPENAI,
     "long": {"over": 272000, "inp": 4, "read": 0.2, "write": 5, "out": 15}},
    {"id": "gpt-6-1-terra", "by": "OpenAI", "name": "gpt-6.1-terra", "inp": 1, "read": 0.05, "write": 1.25, "out": 5, "batch": 0.5, "url": OPENAI,
     "long": {"over": 272000, "inp": 2, "read": 0.1, "write": 2.5, "out": 7.5}},
    {"id": "gpt-6-luna", "by": "OpenAI", "name": "gpt-6-luna", "inp": 0.1, "read": 0.01, "write": 0.125, "out": 0.5, "batch": 0.5, "url": OPENAI,
     "long": {"over": 272000, "inp": 0.2, "read": 0.02, "write": 0.25, "out": 0.75}},
    {"id": "gemini-3-8-flash", "by": "Google", "name": "Gemini 3.8 Flash", "inp": 0.75, "read": 0.075, "write": None, "out": 3.75, "batch": 0.5, "url": GOOGLE,
     "note": "Google also charges for the time a cache is stored; that is not counted here.",
     "later": {"from": "2027-01-01", "inp": 1.5, "read": 0.15, "out": 7.5}},
    {"id": "gemini-3-5-flash-lite", "by": "Google", "name": "Gemini 3.5 Flash-Lite", "inp": 0.3, "read": 0.03, "write": None, "out": 2.5, "batch": 0.5, "url": GOOGLE,
     "note": "Google also charges for the time a cache is stored; that is not counted here."},
]


def public(today=None):
    """The list as it holds on `today`, with its age in days and whether it is too old to lean on."""
    day = today or dt.datetime.now(dt.timezone.utc).date()
    age = max(0, (day - dt.date.fromisoformat(CHECKED)).days)
    out = []
    for m in MODELS:
        x: dict = {k: v for k, v in m.items() if k != "later"}
        late = m.get("later")
        if late and day >= dt.date.fromisoformat(str(late["from"])):
            x.update({k: v for k, v in late.items() if k != "from"})
        elif late:
            x["note"] = "%s Announced from %s: input $%g, output $%g." % (m.get("note", ""), late["from"], late["inp"], late["out"])
        if x.get("write") is None:
            x["write"] = x["inp"]
        out.append(x)
    return {"checked": CHECKED, "age": age, "stale": age > STALE_DAYS, "stale_days": STALE_DAYS, "models": out}
