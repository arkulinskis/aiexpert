"""The freshness ledger: when each module's facts and links were last checked, and what changed (#fresh and every module).

Rules, so the dates stay true:
  - LINKS_OPENED is a day on which every source link was really opened. Links that refused or didn't answer that day are
    in UNREACHED with the reason; take one out only after opening it.
  - FACTS holds the day a module's facts were last read against its sources. A module without an entry shows the month
    it was written. Never move a date because a file was edited.
  - AGES says what in a module goes out of date first. No entry = ideas that change slowly.
  - Add a CHANGES entry (newest first) whenever a fact in a module changes.
"""
LINKS_OPENED = "2026-12-26"
WRITTEN = "2026-11-08"
WRITTEN_LATER = {"adt-data": "2026-11-28", "adt-synthetic": "2026-11-28", "adt-sft": "2026-11-28", "adt-pref": "2026-11-28",
                 "prd-ux": "2026-11-28", "prd-hitl": "2026-11-28", "prd-multimodal": "2026-11-28", "prd-voice": "2026-11-28"}
FACTS = {"sec-owasp": "2026-12-26", "sec-govern": "2026-12-26", "agt-tools": "2026-12-26", "adt-pref": "2026-12-26",
         "core-output": "2026-12-26", "ctx-cache": "2026-12-26", "ops-serve": "2026-12-26", "ops-adapt": "2026-12-26"}
UNREACHED = {
    "https://www.oreilly.com/library/view/ai-engineering/9781098166298/": "the site refuses automatic visits",
    "https://nlp.stanford.edu/IR-book/html/htmledition/evaluation-in-information-retrieval-1.html": "the site did not answer",
    "https://www.canlii.org/en/bc/bccrt/doc/2024/2024bccrt149/2024bccrt149.html": "the site refuses automatic visits",
    "https://www.nature.com/articles/s41586-024-07566-y": "the site was unavailable",
}
AGES = {
    "core-tokens": "Prices and context sizes. The lab uses your own numbers.",
    "core-models": "Which models exist. The lesson teaches how to choose, not which one.",
    "core-output": "Names of output settings at each provider.",
    "ctx-cache": "Cache rules and discounts, which differ per provider.",
    "agt-tools": "The MCP specification and its software kits.",
    "agt-state": "Function names in agent frameworks.",
    "evl-observe": "The OpenTelemetry names for AI calls, which are still being worked on.",
    "sec-injection": "New attack reports. The defences change more slowly.",
    "sec-owasp": "The order and names in the OWASP list, revised every year or two.",
    "sec-govern": "Dates and duties in the EU AI Act.",
    "ops-adapt": "Which providers offer fine-tuning.",
    "ops-serve": "Features of serving software.",
    "adt-sft": "Tool versions and hardware needs.",
    "adt-pref": "Which training methods providers host.",
    "prd-multimodal": "What models can read, which improves often.",
    "prd-voice": "Typical delays of speech models.",
}
CHANGES = [
    ("2026-12-26", "ops-serve", "Read again against the papers and the vLLM documentation; prefix caching and the measured gain of speculative decoding added."),
    ("2026-12-26", "ops-adapt", "Read again against the three papers; the worked example now says its percentages are invented."),
    ("2026-12-26", "core-output", "Several newer models refuse the temperature setting. Structured output only holds for answers that finish: check for refusals and cut-off answers first."),
    ("2026-12-26", "ctx-cache", "Cache rates now differ per model and writing to the cache can cost extra, so the lesson no longer names one rate."),
    ("2026-12-26", "agt-state", "How LangGraph resumes after a pause: the node starts again from its first line, so side effects go after the pause."),
    ("2026-12-26", "evl-observe", "The code example follows the current OpenTelemetry names: provider, prompt name and version, and the span named after the model."),
    ("2026-12-26", "sec-injection", "Prompt injection is still first in the 2026 OWASP list; the lesson and card now say so."),
    ("2026-12-26", "sec-owasp", "Rewritten for the 2026 edition of the OWASP list, with its new order and names."),
    ("2026-12-26", "sec-govern", "EU AI Act dates moved: the high-risk duties now start in December 2027 and August 2028."),
    ("2026-12-26", "agt-tools", "MCP: the July 2026 specification no longer keeps a session between calls; the code example uses the new Python kit."),
    ("2026-12-26", "adt-pref", "OpenAI's self-serve fine-tuning closed on 15 December 2026; the module says so."),
    ("2026-12-26", "evl-observe", "The OpenTelemetry naming rules for AI calls moved to their own repository; links updated."),
]


def of(module_id, sources):
    """{facts, links, unreached: [{label, reason}], ages, changes: [{date, text}]} for one module."""
    return {"facts": FACTS.get(module_id) or WRITTEN_LATER.get(module_id, WRITTEN), "reread": module_id in FACTS, "links": LINKS_OPENED,
            "unreached": [{"label": s[0], "reason": UNREACHED[s[1]]} for s in sources if s[1] in UNREACHED],
            "ages": AGES.get(module_id, ""), "changes": [{"date": d, "text": t} for d, m, t in CHANGES if m == module_id]}


def checked(module_id):
    """The day this module's facts were last read against their sources; for one never read again, the day it was written."""
    return FACTS.get(module_id) or WRITTEN_LATER.get(module_id, WRITTEN)


def quarter(today):
    """What changed this quarter, from CHANGES alone. In a quarter without changes yet, the last one that had some, and it says so."""
    def key(iso):
        return int(iso[:4]), (int(iso[5:7]) - 1) // 3 + 1
    now = (today.year, (today.month - 1) // 3 + 1)
    have = [c for c in CHANGES if key(c[0]) <= now]
    pick = now if any(key(c[0]) == now for c in have) else max((key(c[0]) for c in have), default=now)
    rows = [c for c in have if key(c[0]) == pick]
    return {"name": "%s to %s %d" % (("January", "April", "July", "October")[pick[1] - 1], ("March", "June", "September", "December")[pick[1] - 1], pick[0]),
            "current": pick == now, "changes": len(rows), "modules": len({c[1] for c in rows}),
            "read": sorted(m for m, d in FACTS.items() if key(d) == pick)}
