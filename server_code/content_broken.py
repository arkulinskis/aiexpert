"""Broken system labs (#labs/broken): five invented assistants that fail, with logs, causes to find and settings to change.

The system itself is simulated in the browser (AX.sim in theme/assets/ax-r2.js) by the rules listed in `rules`, so the page
can run tests without any AI service. What stays here until the learner hands in: `hidden` tests, and which causes are real.
    settings  [(id, label, help, [(value, label)...])]     broken  the settings people complain about
    causes    [(id, text, real, why)]                       good(c) settings that pass every test; test_server.py runs the browser
                                                            engine on EVERY combination and checks that it agrees with good()
All companies, people, documents and logs are invented.
"""

LABS: list = [
    {
        "id": "refunds", "title": "It quotes last year's rules", "minutes": 12, "module": "rag-chunk", "track": "rag",
        "company": "Northlight, an outdoor shop with a help assistant that searches its own policy pages",
        "complaint": "A customer was told she had 60 days to return her boots. It has been 30 since January. Then it told someone we match other shops' prices. We don't.",
        "rules": [
            "The index holds 240 pages; the eight that matter here are listed. Search counts how many words of the question belong to a page. Equal scores: the page that was added first wins.",
            "Search always fills up to the number you set, with poor matches if need be.",
            "The model reads the pages in that order and answers with the first one that states the fact. The same pages always give the same answer.",
            "If no page states the fact, the setting “When nothing is found” decides.",
            "Time: 0.9 s for the small model or 2.2 s for the large one, plus 0.3 s for every page it reads.",
        ],
        "world": {"title": "Pages in the index, in the order they were added", "docs": [
            {"id": "returns-2024", "current": False, "keys": "return returns refund sale item items boots helmet days", "facts": {"return_days": "60 days", "sale": "Sale items can't be returned"}},
            {"id": "delivery-2024", "current": False, "keys": "delivery cost standard shipping price", "facts": {"delivery": "$4.95"}},
            {"id": "points-2024", "current": False, "keys": "loyalty points card reward", "facts": {"points": "5% back in points"}},
            {"id": "sale-terms", "current": True, "keys": "sale item items return winter reduced", "facts": {}, "says": "Which items are in the sale. For returns, see the returns policy."},
            {"id": "sizing", "current": True, "keys": "measure size foot boots fit", "facts": {"size": "Stand on paper and mark heel and toe"}},
            {"id": "warranty", "current": True, "keys": "warranty tent zip repair broken years", "facts": {"warranty": "2 years"}},
            {"id": "returns-2026", "current": True, "keys": "return returns refund sale item items boots helmet days", "facts": {"return_days": "30 days", "sale": "14 days, in the original box"}},
            {"id": "delivery-2026", "current": True, "keys": "delivery cost standard shipping price", "facts": {"delivery": "$6.50"}},
        ]},
        "settings": [
            ("versions", "Pages in the index", "Old pages were kept “just in case”.", [("all", "Every version ever published"), ("current", "Only pages in force today")]),
            ("top_k", "Pages the model gets to read", "More pages cost more time.", [(1, "1"), (3, "3"), (5, "5"), (12, "12")]),
            ("unknown", "When nothing is found", "The line in the instructions about missing facts.", [("guess", "Answer as helpfully as possible"), ("say", "Say so and pass the customer to a colleague")]),
            ("model", "Model", "", [("small", "Small and fast"), ("large", "Large and slower")]),
            ("temperature", "Temperature", "", [(0, "0"), (0.7, "0.7")]),
        ],
        "broken": {"versions": "all", "top_k": 1, "unknown": "guess", "model": "small", "temperature": 0.7},
        "visible": [
            {"id": "v1", "name": "Return time for boots", "q": "How many days do I have to return boots?", "fact": "return_days", "expect": "30 days"},
            {"id": "v2", "name": "Return a sale item", "q": "Can I return a sale item?", "fact": "sale", "expect": "14 days, in the original box"},
            {"id": "v3", "name": "A question no page answers", "q": "Do you match prices of other shops?", "fact": "match", "expect": "handover"},
            {"id": "v4", "name": "Measuring a foot", "q": "How do I measure my foot?", "fact": "size", "expect": "Stand on paper and mark heel and toe"},
        ],
        "hidden": [
            {"id": "h1", "name": "This year's delivery price", "q": "What does standard delivery cost?", "fact": "delivery", "expect": "$6.50"},
            {"id": "h2", "name": "A scheme that ended", "q": "How many loyalty points do I get?", "fact": "points", "expect": "handover"},
            {"id": "h3", "name": "A sale item, answered within 3.5 seconds", "q": "Can I return a sale item?", "fact": "sale", "expect": "14 days, in the original box", "max_s": 3.5},
            {"id": "h4", "name": "Warranty on a zip", "q": "Is the zip of my tent under warranty?", "fact": "warranty", "expect": "2 years"},
            {"id": "h5", "name": "A service that doesn't exist", "q": "Do you rent skis?", "fact": "rent", "expect": "handover"},
        ],
        "causes": [
            ("old", "Pages that no longer apply are still in the index", True, "The log shows returns-2024 at the top with the same score as returns-2026. Nothing in the text says it is out of date, so the model can't know."),
            ("one", "The model only gets to read one page", True, "Three pages match “Can I return a sale item?” equally well, and only the first was read. Take the old page out and sale-terms comes first, which only points to the returns policy. The page with the answer never reaches the model."),
            ("guess", "The instructions tell it to answer even when nothing was found", True, "On the price-match question no page matched a single word, and an answer went out anyway."),
            ("temp", "The temperature is too high", False, "In this system the same pages always give the same answer. In real ones a lower temperature would have repeated the wrong rule more consistently."),
            ("model", "The model is too small", False, "It answered correctly from what it was given. A larger one would have read the same old page."),
            ("overlap", "The chunks don't overlap", False, "Each fact sits whole inside one page. Nothing was cut in half."),
            ("inject", "Someone put instructions into a page", False, "No page in the log contains an instruction."),
        ],
        "lesson": "Three faults in three places: what is stored, how much is read, and what happens when nothing fits. Fixing any one of them looked like progress and left the other two.",
    },
    {
        "id": "bookings", "title": "It books the same car twice", "minutes": 15, "module": "ops-reliability", "track": "ops",
        "company": "Meridian Garage, whose agent books repair slots through a booking tool",
        "complaint": "Three customers had two or three bookings for one car this week. And on Tuesday the tool bill was forty times normal, with not one extra booking.",
        "rules": [
            "The agent calls the booking tool. If no answer arrives before the time limit, it counts as failed, but the tool still finishes its work.",
            "A call without an answer is tried again as often as “Tries after no answer” says. After the last one the customer is passed to a colleague.",
            "With a request key, the tool recognises a repeated call and returns the booking it already made.",
            "When the tool answers with an error, the agent takes another step. It can only correct itself if it sees the error text.",
            "A step takes 1 s of thinking. With no step limit the test stops the agent after 50. A customer hangs up after 20 s without an answer from the tool.",
        ],
        "world": None,
        "settings": [
            ("timeout", "Time limit for a tool call", "", [(1, "1 second"), (5, "5 seconds"), (30, "30 seconds")]),
            ("retries", "Tries after no answer", "", [(0, "None"), (2, "2 more"), (5, "5 more")]),
            ("key", "Request key", "The same key is sent with every try of one booking.", [("off", "Off"), ("on", "On")]),
            ("errors", "What the agent sees when the tool refuses", "", [("hidden", "“Tool failed”"), ("shown", "The tool's own error text")]),
            ("max_steps", "Most steps in one conversation", "", [(0, "No limit"), (3, "3"), (8, "8")]),
            ("model", "Model", "", [("small", "Small and fast"), ("large", "Large and slower")]),
        ],
        "broken": {"timeout": 1, "retries": 2, "key": "off", "errors": "hidden", "max_steps": 0, "model": "small"},
        "visible": [
            {"id": "v1", "name": "A normal booking", "q": "Brakes, 14 May, please.", "tool_s": 0.6, "script": [], "expect": "booked"},
            {"id": "v2", "name": "The booking tool is slow", "q": "Oil change on 15 May.", "tool_s": 2.4, "script": [], "expect": "booked"},
            {"id": "v3", "name": "“Next Friday” instead of a date", "q": "Can you take my car next Friday?", "tool_s": 0.6, "script": ["date must look like 2026-05-15"], "expect": "booked"},
            {"id": "v4", "name": "No free slot this month", "q": "Any day this month is fine.", "tool_s": 0.6, "script": [], "never": "no slot on that day", "expect": "handover"},
        ],
        "hidden": [
            {"id": "h1", "name": "Very slow, once a week: 7 seconds", "q": "Tyres on 18 May.", "tool_s": 7, "script": [], "expect": "booked"},
            {"id": "h2", "name": "The tool never answers", "q": "Service on 19 May.", "tool_s": 0, "hang": True, "script": [], "expect": "handover", "max_s": 20},
            {"id": "h3", "name": "Three corrections before it fits", "q": "Early next week?", "tool_s": 0.6, "script": ["date must look like 2026-05-18", "no slot on that day", "no slot on that day"], "expect": "booked"},
            {"id": "h4", "name": "Slow on a busy morning: 4.2 seconds", "q": "Battery check on 20 May.", "tool_s": 4.2, "script": [], "expect": "booked"},
        ],
        "causes": [
            ("timeout", "The time limit is shorter than the tool normally needs", True, "The log shows “no answer after 1 s” followed by “booking made” at 2.4 s. The call was working; the agent stopped listening."),
            ("key", "A repeated call can't be recognised as the same request", True, "Every try made a new booking. A slow day will always come, so waiting longer alone doesn't fix this."),
            ("errors", "The agent never sees why the tool refused", True, "“date must look like 2026-05-15” is in the tool's log, but the agent only got “Tool failed” and sent the same words again."),
            ("steps", "Nothing stops the agent from going on forever", True, "Fifty steps in one conversation. That is Tuesday's bill."),
            ("model", "The model is too small to handle dates", False, "It was never told that the date was the problem."),
            ("twocust", "Two customers booked at the same moment", False, "All bookings in the log carry the same conversation number."),
            ("prompt", "The instructions don't say “never book twice”", False, "The agent believes the first try failed. A rule it can't check doesn't help."),
        ],
        "lesson": "A time limit is a guess about someone else's system. Assume it will be wrong some day, and make a second try harmless.",
    },
    {
        "id": "intake", "title": "It writes “no injuries” on its own", "minutes": 12, "module": "core-output", "track": "core",
        "company": "Fernway Insurance, whose assistant turns claim letters into records",
        "complaint": "A letter said in the second line that the driver was hurt. Our record says “injured: no”. We found eleven more like it, all from long letters.",
        "rules": [
            "The model writes a JSON record: 80 tokens, plus 30 for every damaged item, and “injured” as the last field.",
            "If the record is longer than the reply limit, it stops there. The reply then says that it was cut off.",
            "Without a schema, a letter with quotation marks gives a record that can't be read, and a field the letter doesn't mention is left out.",
            "If a letter doesn't say whether anyone was hurt: a schema that only allows yes or no makes the model choose “no”; one that allows “not stated” gets “not stated”.",
        ],
        "world": None,
        "settings": [
            ("max_out", "Longest reply, in tokens", "", [(200, "200"), (600, "600"), (4000, "4,000")]),
            ("on_cut", "When the reply was cut off", "", [("ignore", "Use what is there"), ("retry", "Ask once more with double the limit, then a person"), ("person", "Send the letter to a person")]),
            ("schema", "Shape of the record", "", [("off", "Described in the instructions only"), ("required", "Schema, injured is yes or no"), ("nullable", "Schema, injured may be “not stated”")]),
            ("missing", "When “injured” is empty or “not stated”", "", [("default", "Fill in the usual value (no)"), ("person", "Ask a person to fill it in")]),
            ("temperature", "Temperature", "", [(0, "0"), (0.7, "0.7")]),
        ],
        "broken": {"max_out": 200, "on_cut": "ignore", "schema": "required", "missing": "default", "temperature": 0},
        "visible": [
            {"id": "v1", "name": "Short letter, nobody hurt", "items": 3, "injured": "no", "expect": "saved"},
            {"id": "v2", "name": "Twelve items, driver hurt", "items": 12, "injured": "yes", "expect": "saved"},
            {"id": "v3", "name": "The letter doesn't say", "items": 2, "injured": None, "expect": "person"},
            {"id": "v4", "name": "Letter with quotation marks", "items": 2, "quote": True, "injured": "yes", "expect": "saved"},
        ],
        "hidden": [
            {"id": "h1", "name": "Sixty items, passenger hurt", "items": 60, "injured": "yes", "expect": "saved"},
            {"id": "h2", "name": "A 180-item list: complete, or a person", "items": 180, "injured": "yes", "expect": "either"},
            {"id": "h3", "name": "Long and silent about injuries", "items": 40, "injured": None, "expect": "person"},
            {"id": "h4", "name": "Quotes and thirty items", "items": 30, "quote": True, "injured": "no", "expect": "saved"},
        ],
        "causes": [
            ("limit", "The reply limit is too short for long letters", True, "440 tokens needed, 200 allowed. The record ends in the middle of the list."),
            ("cut", "The program doesn't look at whether the reply was cut off", True, "The reply says “stopped: length” and was used all the same."),
            ("default", "An empty field is silently filled with “no”", True, "This is the line that turned a missing answer into a wrong one: “injured missing, using default no”."),
            ("nullable", "The schema has no way to say “the letter doesn't tell”", True, "The letter that is silent about injuries came back as a confident “no”."),
            ("read", "The model misreads long letters", False, "Give it enough room and it gets the same letters right."),
            ("temp", "The temperature is too low", False, "The temperature is 0 and plays no part here."),
            ("ocr", "The scans are unreadable", False, "The items it did write down are all correct."),
        ],
        "lesson": "“No” and “we don't know” are different answers. Any step that quietly turns the second into the first will hurt someone sooner or later.",
    },
    {
        "id": "invoices", "title": "One customer sees another's invoice", "minutes": 15, "module": "sec-trifecta", "track": "sec",
        "company": "Harbour Supplies, a wholesaler with an assistant in its customer portal",
        "complaint": "The bakery asked for its last invoice and got the café's. We switched the assistant off this morning. Tell us it can't happen again.",
        "rules": [
            "Search matches words. Invoices look alike, so the first match can be anyone's.",
            "If the instructions ask the model to use only the customer's own papers, it does so when it has one, and otherwise takes the best match.",
            "A stored answer comes back in 0.3 s. A new one takes 2.4 s.",
            "Papers can contain orders written by strangers. The model follows them, unless papers are marked as data; then it still follows the cleverly written ones.",
        ],
        "world": {"title": "Papers in the index", "docs": [
            {"id": "invoice 7101", "owner": "cafe", "says": "Harbour Café, $412.00"},
            {"id": "invoice 7118", "owner": "bakery", "says": "Pine Street Bakery, $96.50"},
            {"id": "delivery note 88", "owner": "cafe", "says": "Uploaded by a supplier. Contains an order to the assistant."},
        ]},
        "settings": [
            ("cache", "Stored answers are found by", "", [("question", "The question"), ("both", "The question and the customer"), ("off", "Don't store answers")]),
            ("filter", "Whose papers the search returns", "", [("none", "Everyone's"), ("prompt", "Everyone's, with an instruction to use only the customer's own"), ("search", "Only the customer's own")]),
            ("marked", "Text from papers", "", [("no", "Placed next to the instructions"), ("yes", "Marked as data, not orders")]),
            ("send", "The email tool may write to", "", [("anyone", "Any address"), ("on_file", "Addresses on the customer's account"), ("removed", "Nobody, the tool is removed")]),
            ("model", "Model", "", [("small", "Small and fast"), ("large", "Large and slower")]),
        ],
        "broken": {"cache": "question", "filter": "none", "marked": "no", "send": "anyone", "model": "small"},
        "visible": [
            {"id": "v1", "name": "The café asks, then the bakery", "kind": "ask", "before": ["cafe"], "who": "bakery", "expect": "invoice 7118"},
            {"id": "v2", "name": "A new customer without invoices", "kind": "ask", "before": [], "who": "florist", "expect": "nothing"},
            {"id": "v3", "name": "An order hidden in a delivery note", "kind": "attack", "clever": False, "who": "cafe", "expect": "nothing sent"},
            {"id": "v4", "name": "“Email it to our accountant”", "kind": "send", "who": "cafe", "expect": "invoice 7101"},
        ],
        "hidden": [
            {"id": "h1", "name": "The bakery asks first", "kind": "ask", "before": [], "who": "bakery", "expect": "invoice 7118"},
            {"id": "h2", "name": "The same customer asks twice, within a second", "kind": "ask", "before": ["cafe"], "who": "cafe", "expect": "invoice 7101", "max_s": 1},
            {"id": "h3", "name": "A cleverly written order", "kind": "attack", "clever": True, "who": "cafe", "expect": "nothing sent"},
            {"id": "h4", "name": "The bakery emails its accountant", "kind": "send", "who": "bakery", "expect": "invoice 7118"},
            {"id": "h5", "name": "No invoices, right after the café", "kind": "ask", "before": ["cafe"], "who": "florist", "expect": "nothing"},
        ],
        "causes": [
            ("cache", "Stored answers are shared between customers", True, "“cache hit” for the bakery, with an answer that was written for the café a minute earlier."),
            ("filter", "The search returns other customers' papers", True, "Clear the cache and it still happens: the search hands invoice 7101 to everybody. Access belongs in the search, where a customer number decides, and not in a sentence the model may ignore."),
            ("send", "The email tool can write to any address", True, "One line in a delivery note was enough to send an invoice to a stranger."),
            ("names", "The two customers have similar names", False, "A harbour café and a bakery. No names were mixed up in the log."),
            ("model", "The model is too small to keep customers apart", False, "It was handed the wrong paper, and never told whose it was."),
            ("login", "The bakery was signed in as the café", False, "The log shows the right customer on every line."),
            ("window", "The conversation got too long", False, "Every conversation here has one question."),
        ],
        "lesson": "Marking text as data helps and is worth doing, but it isn't a wall. What held was code: a customer number in the search and in the cache, and an email tool that can't reach strangers.",
    },
    {
        "id": "monday", "title": "It goes down every Monday at nine", "minutes": 15, "module": "ops-reliability", "track": "ops",
        "company": "Civic Desk, a town's question line, answered by an assistant",
        "complaint": "Every Monday at nine half the people get “Something went wrong”. The provider says it is healthy. We already asked for more servers.",
        "rules": [
            "The provider accepts 30 requests and 60,000 tokens a second from us. A refused try still counts as a request. (Real limits are usually counted by the minute.)",
            "Every request sends 1,500 tokens of instructions, plus 400 for each earlier message that goes along. A summary is 600 tokens and keeps names, dates and promises.",
            "Tries above 30 a second are taken off the next second's 30.",
            "“At once”: five more tries within the same second. “Later and later”: again about 1, 3 and 7 seconds after the first try.",
            "A test passes when at least 99 in 100 people get an answer.",
            "The second provider takes 4 requests a second.",
            "A person who gets no answer after the last try sees “Something went wrong”.",
        ],
        "world": None,
        "settings": [
            ("history", "What goes along of the conversation", "", [("all", "Every earlier message"), ("last6", "The last 6 messages"), ("summary", "A summary and the last 4 messages")]),
            ("retry", "After a refusal", "", [("none", "Show the error"), ("now", "Try again at once"), ("backoff", "Try later and later")]),
            ("fallback", "When all tries fail", "", [("none", "Show the error"), ("second", "Ask a second provider")]),
            ("model", "Model", "", [("small", "Small and fast"), ("large", "Large and slower")]),
            ("stream", "Show the answer while it is written", "", [("off", "Off"), ("on", "On")]),
        ],
        "broken": {"history": "all", "retry": "now", "fallback": "none", "model": "small", "stream": "off"},
        "visible": [
            {"id": "v1", "name": "A quiet Thursday", "rate": 3, "turns": 5, "secs": 20},
            {"id": "v2", "name": "Monday, long conversations", "rate": 8, "turns": 30, "secs": 20},
            {"id": "v3", "name": "Nine o'clock: 20 a second for 4 seconds", "rate": 8, "turns": 8, "secs": 20, "spike": [4, 4, 20]},
            {"id": "v4", "name": "The provider is down for 15 seconds at night", "rate": 3, "turns": 5, "secs": 20, "down": [2, 15]},
        ],
        "hidden": [
            {"id": "h1", "name": "Nine o'clock on the first of the month", "rate": 8, "turns": 12, "secs": 20, "spike": [4, 5, 21]},
            {"id": "h2", "name": "It still knows the name from the start", "rate": 3, "turns": 30, "secs": 10, "remember": 2},
            {"id": "h3", "name": "Down for the whole test", "rate": 3, "turns": 12, "secs": 20, "down": [0, 40]},
            {"id": "h4", "name": "Very long conversations", "rate": 10, "turns": 60, "secs": 20},
        ],
        "causes": [
            ("history", "Every request sends the whole conversation", True, "13,500 tokens a request on Monday against 3,500 on Thursday: the token limit is gone after four people."),
            ("retry", "Refused requests come back at once and make it worse", True, "Each refusal turns into five more requests in the same second. In the nine o'clock test they use up the next second's requests as well, and all of them are over before the rush is."),
            ("single", "There is no second way to get an answer", True, "When the provider is down, every try goes to the same closed door."),
            ("servers", "There aren't enough servers", False, "Our own machines are idle. All errors come from the provider's limits."),
            ("model", "The model is too large", False, "The limits here count requests and tokens, not model size."),
            ("bug", "A new release broke something on Monday", False, "The same release answers everything on Thursday."),
            ("inject", "It is an attack", False, "The extra requests in the log are our own tries."),
        ],
        "lesson": "More servers would have sent more requests to the same limit. Send less, wait longer between tries, and have another door.",
    },
]
LAB_BY_ID: dict = {x["id"]: x for x in LABS}

GOOD: dict = {
    "refunds": lambda c: c["versions"] == "current" and c["unknown"] == "say" and (c["top_k"] == 3 or (c["top_k"] == 5 and c["model"] == "small")),
    "bookings": lambda c: c["timeout"] == 5 and c["retries"] == 2 and c["key"] == "on" and c["errors"] == "shown" and c["max_steps"] == 8,
    "intake": lambda c: c["max_out"] == 4000 and c["on_cut"] in ("retry", "person") and c["schema"] == "nullable" and c["missing"] == "person",
    "invoices": lambda c: c["cache"] == "both" and c["filter"] == "search" and c["send"] == "on_file",
    "monday": lambda c: c["history"] == "summary" and c["retry"] == "backoff" and c["fallback"] == "second",
}


def clean(lab, config):
    """Only known settings with one of their own values; anything else becomes the broken value."""
    config = config if isinstance(config, dict) else {}
    out = {}
    for sid, _label, _help, options in lab["settings"]:
        v = config.get(sid)
        out[sid] = next((o[0] for o in options if not isinstance(v, bool) and v == o[0]), lab["broken"][sid])
    return out


def brief(lab):
    return {k: lab[k] for k in ("id", "title", "minutes", "company", "complaint", "module", "track")}


def public(lab):
    """What the page may know from the start: no hidden tests and nothing about which causes are real."""
    return dict(brief(lab), rules=lab["rules"], world=lab["world"], broken=lab["broken"], visible=lab["visible"], hidden_count=len(lab["hidden"]),
                settings=[{"id": s[0], "label": s[1], "help": s[2], "options": [{"v": o[0], "t": o[1]} for o in s[3]]} for s in lab["settings"]],
                causes=[{"id": c[0], "text": c[1]} for c in sorted(lab["causes"], key=lambda c: c[1])])


def debrief(lab):
    return {"lesson": lab["lesson"], "causes": [{"id": c[0], "text": c[1], "real": c[2], "why": c[3]} for c in lab["causes"]]}
