"""Paper to practice (#papers): real papers, each on one page in our own words, with when NOT to use the idea.

`read` says honestly how much was opened on READ_ON: "full" (the paper's text) or "abstract" (its abstract page).
Add a paper only after opening it. Numbers are the authors' own and only hold for their tests.
"""
READ_ON = "2026-12-27"
PAPERS: list = [
    {"id": "design-patterns", "title": "Design Patterns for Securing LLM Agents against Prompt Injections", "authors": "Beurer-Kellner and others", "when": "June 2025", "url": "https://arxiv.org/abs/2506.08837", "read": "full", "modules": ["sec-trifecta", "sec-injection"],
     "one": "Give up some freedom for the agent, and a hidden instruction has nothing left to use.",
     "found": ["Six ways to build an agent so that text from strangers can't steer what it does: choose from fixed actions only, plan before reading, handle each document apart, split into a trusted and an untrusted model, write code first and run it later, and drop what is no longer needed.", "The authors go through ten example systems and show which pattern fits, and what is lost each time.", "They say plainly that a general agent that reads anything and may do anything can't be made safe this way."],
     "monday": ["List what your agent reads that a stranger could have written.", "List what it can do that can't be undone.", "Where the two meet, choose the simplest pattern that still does the job. Often that is a fixed list of actions."],
     "not": "Your assistant only reads your own checked documents and can't act. Then the extra structure costs you flexibility and protects against little."},
    {"id": "always-fall", "title": "AI Agents May Always Fall for Prompt Injections", "authors": "Abdelnabi and Bagdasarian", "when": "May 2026, revised November 2026", "url": "https://arxiv.org/abs/2605.17634", "read": "abstract", "modules": ["sec-injection"],
     "one": "Marking text as “only data” isn't enough, because whether an instruction is fine depends on the situation.",
     "found": ["Many defences try to separate instructions from data. The authors argue that attackers can bend the context instead, so that a harmful request looks appropriate.", "They describe the problem with an idea from privacy research: whether information may flow depends on who, to whom and why.", "From this they argue that no defence can be right in every case: it will block some good requests or let some bad ones through."],
     "monday": ["Don't plan on a filter that catches everything.", "Limit what a fooled agent can do: fewer rights, approval for what can't be undone.", "Test with requests that are fine in one situation and wrong in another."],
     "not": "Don't read it as “defences are useless”. Marking text and filtering still stop simple attacks. It is an argument about what can be guaranteed."},
    {"id": "agents-md", "title": "Evaluating AGENTS.md", "authors": "Gloaguen, Mündler-Sasahara, Müller, Raychev and Vechev", "when": "2026, version 3 from September", "url": "https://arxiv.org/abs/2602.11988", "read": "full", "modules": ["ctx-why", "agt-tools"],
     "one": "Instruction files for coding agents cost more and helped little, above all when a model wrote them.",
     "found": ["On two sets of coding tasks (300 and 138), files written by a model changed success by about -0.5% and -2%, too little to tell from chance, and raised cost by 20 to 23%.", "Files written by the developers themselves gave about +2.4%, which could also be chance, for up to 19% more cost.", "Agents did follow the files: they ran more tests and searched more. That is where the extra cost came from."],
     "monday": ["Delete the file a tool generated for you, or cut it to what the README doesn't say.", "Keep the odd facts: the unusual build command, the folder nobody may touch.", "Compare cost and success on ten of your own tasks, with and without it."],
     "not": "Your project has rules nobody could guess from the code. The study used public Python projects, which models know well; a private codebase may differ."},
    {"id": "complexity-trap", "title": "The Complexity Trap", "authors": "Lindenbauer and others", "when": "October 2025, version 3", "url": "https://arxiv.org/abs/2508.21433", "read": "full", "modules": ["ctx-long", "agt-state"],
     "one": "Hiding old tool results worked about as well as having a model summarise them, and is much simpler.",
     "found": ["Coding agents fill their context mostly with tool output. Replacing results older than ten turns with a short note cut the cost to about half in four of five setups, with similar success.", "Summaries written by a model weren't better, and made runs longer.", "Using both together saved another 7 to 11%."],
     "monday": ["Measure how much of your context is old tool output.", "Hide it first; keep a line that says what was there and how to get it again.", "Add summaries only if tests show that something is missing."],
     "not": "Your provider bills cached text at a small part of the price. Changing old messages breaks the cache: a study revised in November 2026 (arXiv 2610.34763) cut the prompt by a third, but had to process about seven times as much text from scratch. Do the sum for your own prices."},
    {"id": "tau-bench", "title": "τ-bench: tool, agent and user in real-world domains", "authors": "Yao, Shinn, Razavi and Narasimhan", "when": "June 2024", "url": "https://arxiv.org/abs/2406.12045", "read": "full", "modules": ["agt-workflows", "evl-sets"],
     "one": "An agent that succeeds once may fail the same task the next time. Count how often it succeeds every time.",
     "found": ["Agents talked with a simulated customer, used tools and had to follow a shop's or an airline's rules.", "The best model then solved 61% of the shop tasks and 35% of the airline tasks.", "Asked to do the same shop task eight times, it got all eight right in fewer than 25% of tasks."],
     "monday": ["Run every test case several times, not once.", "Report “right every time” next to “right on average”.", "Check the state of the database at the end, not how nice the chat was."],
     "not": "The task has no lasting effect and people can simply ask again. And the 2024 scores say nothing about today's models; the way of measuring is what lasts."},
    {"id": "evalgen", "title": "Who Validates the Validators?", "authors": "Shankar and others", "when": "April 2024", "url": "https://arxiv.org/abs/2404.12272", "read": "full", "modules": ["evl-judge", "evl-errors"],
     "one": "You can't write all your quality rules first: people discover what they want while labelling.",
     "found": ["A tool suggested checks and compared them with people's labels, so that people could keep the checks that agreed with them.", "Nine practitioners changed their rules while labelling. The authors call it criteria drift.", "They judged checks on two numbers: how many bad answers were caught, and how many good ones were failed by mistake."],
     "monday": ["Label 20 answers before you write a judge prompt.", "Expect to go back to the first labels after the twentieth.", "Keep both error counts for each check."],
     "not": "The rule is fixed from outside, such as a legal text. Then your labels must follow the rule, and not the other way round."},
    {"id": "mast", "title": "Why Do Multi-Agent LLM Systems Fail?", "authors": "Cemri and others", "when": "October 2025, version 3", "url": "https://arxiv.org/abs/2503.13657", "read": "full", "modules": ["agt-multi", "evl-errors"],
     "one": "Teams of agents mostly fail through unclear roles, missing hand-overs and nobody checking the result.",
     "found": ["From more than 1,600 recorded runs of seven systems the authors made a list of 14 ways to fail, in three groups: how the system was set up, agents out of step with each other, and checking the result.", "Setup problems were the largest group, with somewhat under half of the failures.", "Clearer roles and better checks helped in their tests, but didn't solve everything."],
     "monday": ["Take 20 failed runs and tag each with one of the 14.", "Fix setup first: who does what, when is it finished.", "Give the last check something to check against, such as tests or a list."],
     "not": "One agent does the job. Then you don't need the list, and you certainly don't need more agents."},
    {"id": "frugal", "title": "FrugalGPT", "authors": "Chen, Zaharia and Zou", "when": "May 2023", "url": "https://arxiv.org/abs/2305.05176", "read": "abstract", "modules": ["ops-cost", "core-models"],
     "one": "Ask a cheap model first and go to an expensive one only when the answer doesn't look good enough.",
     "found": ["Prices of models differed by a factor of a hundred, and cheap ones were often right where expensive ones were wrong.", "A learned chain of models matched the best single model of the time with up to 98% lower cost in their tests.", "For the same cost, it could also be up to 4% more accurate."],
     "monday": ["Look at your logs: which requests does a small model already answer well?", "Decide how the program will notice a weak answer. This is the hard part.", "Count the second call too: a chain that always goes on costs more than one good call."],
     "not": "People wait for the answer and most requests end up at the large model anyway. And you have no reliable way to tell a weak answer from a good one."},
    {"id": "hyde", "title": "Precise Zero-Shot Dense Retrieval without Relevance Labels (HyDE)", "authors": "Gao, Ma, Lin and Callan", "when": "December 2022", "url": "https://arxiv.org/abs/2212.10496", "read": "abstract", "modules": ["rag-hybrid"],
     "one": "Let a model write a made-up answer, and search with that instead of the question.",
     "found": ["A question and its answer often share few words. An invented answer looks more like the document you want.", "Wrong details in the invention matter less, because it is only used to find real documents.", "Without any training data, it clearly beat the untrained search model it was built on and came close to trained ones."],
     "monday": ["Try it on the ten questions your search gets wrong.", "Search with the question and with the invention, and merge the two lists.", "Compare recall, and add the time and cost of the extra model call."],
     "not": "People search for exact numbers, names or error codes: an invention adds wrong ones. It is also a poor fit when the topic is so new that the model can only guess."},
]
PAPER_BY_ID: dict = {x["id"]: x for x in PAPERS}


def brief(p):
    return {k: p[k] for k in ("id", "title", "authors", "when", "one")}
