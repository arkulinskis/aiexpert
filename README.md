# AI Expert

**AI Expert** is a free training and certification site for AI engineers who want to build AI products that hold up in
production, not just in a demo. Nine programs (LLM Foundations, Context Engineering, Production RAG, Agents, Evaluation,
Security, LLMOps, Data and Model Adaptation, AI Product Systems) teach through short sourced briefings, step-by-step worked
examples (often with code), spaced-repetition drills, "demo or production?" judgement calls, written production scenarios,
in-browser labs, real incident files and self-assessed final exams with verifiable certificates. Built on [Anvil](https://anvil.works) as native Anvil Forms (Python + HTML templates, a layout, custom
components, RepeatingPanels).

- **App repo:** github.com/arkulinskis/aiexpert (branch `master`). Anvil pulls `master`.
- **Live:** not published yet (waiting for the Anvil clone).
- **Inspiration:** an Instagram reel contrasting "wannabe" and "$200K" AI engineers (naive RAG vs hybrid search with
  reranking and retrieval evals; "LLM in a loop" vs scoped tools and controlled state; prompt tricks vs context, data and
  evaluation). The landing page's demo-vs-production pipeline and table come from it.

## What it does

**For everyone (no account needed):**
- **Daily 5** (`#daily`, landing hero link, dashboard card, member menu): the same five "Demo or production?" calls for
  everyone each day (a fixed shuffle of all 108, five a day, so each comes round every ~22 days; server_code/Daily.py).
  One card at a time: Production practice / Demo trap, then the verdict, the why, "N% of today's players called it right"
  (shown from 5 plays) and "Learn it: <module>". End screen: score, marks, streak, Copy result
  (`AI Expert Daily #12 · 4/5 ✓✓✗✓✓ aiexpert.anvil.app/#daily`, LinkBox fallback), LinkedIn share, time to the next five,
  and the five explained. Members: +10 XP once a day (keeps the streak; daily_runs). Guests: streak in localStorage.
- **Landing page** (`#landing`): the hero is a before/after diagram (drag handle, keyboard too): a demo-grade RAG pipeline
  vs the production pipeline (rewrite, BM25 + vectors, RRF, rerank, eval gate, cited answer, tracing). Then the
  "what the demo says / what production needs" table, how learning works, the 9 programs, the 5 labs, 3 incident files,
  the sample certificate with a credential lookup, the Honour Roll and an honest FAQ (free, not accredited, no job promise).
- **Programs** (`#tracks`, `#tracks/<id>`): 9 programs x 4 modules + a capstone each (36 modules, 396 drills: 288 recall
  cards + 108 "demo or production?" calls, 45 challenges). Foundations + any three specialist certificates earns the
  **AI Architect** credential. Programs 8 and 9 (added 2026-11-28): **Data and Model Adaptation** (`adt`: data pipelines,
  synthetic data and distillation, SFT with LoRA, preference and reinforcement fine-tuning) and **AI Product Systems**
  (`prd`: UX for a fallible model, human in the loop, documents/images/audio as input, voice agents).
- **Module briefings** (`#module/<id>`): the briefing, a **worked example** (numbered steps, plus code where it fits:
  Pydantic validation, tool schemas, an MCP server, RRF, recall/MRR, idempotency keys, OpenTelemetry GenAI spans,
  KV-cache memory, retries with backoff, LoRA training data, DPO pairs...), Do / Avoid, incident files, sources,
  further reading from the Library, and a link to the module's lab where there is one.
- **Labs** (`#labs`, `#labs/<id>`), all in the browser (theme/assets/ax-labs.js):
  - *Token and cost calculator*: a support-summary feature at $27,720/month; get it under a $9,000 budget with shorter
    output, prompt caching, batch and routing (editable example prices).
  - *Chunking workbench*: fixed vs structure-aware chunks, overlap, section headers; four test questions must land whole
    and labelled in one chunk.
  - *Hybrid retrieval lab*: 16 IT articles, 10 queries; real BM25, a simulated "vector" search (a synonym/concept map,
    labelled as such), RRF fusion with adjustable k, a reranker; recall@3 and MRR per configuration
    (BM25 50% · vectors 80% · hybrid 90% · hybrid + rerank 100%).
  - *Judge calibration lab*: label 16 answers, then see the LLM judge's agreement, TPR, TNR and Cohen's kappa against your
    labels; the judge misses long confident wrong answers (verbosity bias).
  - *Error analysis lab* (`#labs/traces`, module evl-errors): 20 traces from a fictional rental-viewing assistant (user,
    retrieved context, tool calls, final answer on one screen); jot a note, tag the first failure (ignored constraint ·
    wrong tool arguments · invented policy · stale facts · too long · no problem); after all 20: your Pareto next to the
    expert's (6/4/3/2/1/4), agreement and the expert's reasoning where you differ; then pick the first two evals from six.
- **The Library** (`#library`, `#library/<program>`): 93 hand-picked resources (papers, guides, courses, books, videos,
  tools, standards), each linking to the original, filterable by program, kind, free only, and searchable.
- **Incident files** (`#cases`, `#cases/<id>`): 21 real, sourced cases (Air Canada's chatbot ruling, Mata v. Avianca,
  Deloitte Australia's report, NYC MyCity, Google AI Overviews, DPD, Cursor's support bot, Replit's deleted database,
  EchoLeak, the GitHub MCP leak, Slack AI, Amazon Q's wiper prompt, McHire's 123456, OpenAI's sycophancy rollback,
  Klarna, Anthropic's Contextual Retrieval and multi-agent research system, Project Vend, the $1 Chevy Tahoe chatbot,
  McDonald's IBM drive-thru test, Taco Bell's 18,000 water cups), filterable by kind.
- **Verify a credential** (`#verify/<code>`, shows how many pieces of evidence the holder chose) and **certificate pages**
  (`#certificate/<code>`), plus the Honour Roll. **Evidence** (opt-in): the holder ticks their capstone answer, best
  challenge answers and a self-reported https project link (Choose evidence to show, `#certificate/<code>/evidence`,
  "Add evidence" on each credential card); visitors see the answers exactly as submitted, the self-assessed rubric
  ticks and the model answer folded. AI Architect shows its component certificates. Table cert_evidence.

**For members:**
- **Dashboard** (`#home`): rank (Prompt Tinkerer → Distinguished Architect) and XP, streak, drills due, this week of the
  study plan (or an invitation to make one), exams ready, continue where you left off, every program's progress,
  credentials, incident of the day, Honour Roll.
- **Study plan** (`#plan`): choose background (software engineer, data/ML, new to programming, product/eng leader), goal
  (land a role, ship a feature, lead projects) and hours a week (3/5/8/12); get every module and final exam scheduled week
  by week with dates, ticks for what's done, "weeks behind" and a restart button; warm-up resources for the background.
- **Drills** (`#study/review`, `#study/<module>`): recall cards and "Demo or production?" calls, Leitner boxes 0-6
  (due after 0/1/3/7/16/35/90 days); keys Space / 1 / 2.
- **Challenges** (`#challenge/<id>`): a production scenario per module; write your design, compare with the model answer,
  tick the rubric (70% to pass).
- **Module completion** = briefing read + every drill learned + challenge ≥ 70%.
- **Final examination** (`#exam/<program>`): honour code, 12 recall items (80%) + the capstone (70%); pass → certificate
  `AIX-<CODE>-<YEAR>-<6 chars>`; AI Architect is issued automatically with Foundations + 3 specialist certificates.
- **Labs** record a member's first completion (+15 XP). **Reading list**: Save any Library resource.
- **Credentials** (`#credentials`), **Profile** (name on certificates, job title, Honour Roll opt-in, theme, password).

**For admins** (`#admin`; your admin email (App Secret `admin_emails`) becomes admin on first sign-in): overview, credentials (search,
revoke/reinstate), feedback inbox (older messages), users, demo data (six fictional AI engineers with progress and
certificates, marked as sample records).

## Lifetime access ($34)

One $34 payment unlocks the paid extras for good (branch `lifetime-34`, not deployed yet).

- **Free:** All training stays free: every program, module, lab, incident file, daily drill and the Library.
- **Paid:** **The final exam and the certificate**: `server_code/Exams.py` `submit_exam` refuses without lifetime access (so no credential is issued); `Pages/Exam` `begin_button_click` shows the offer. Certificates already issued stay valid and verifiable.
- **Off until** the App Secret `stripe_secret_key` is set: until then the app looks and behaves exactly as before (no prices, no locks). Setup: `APP_MAKER/money/lifetime/STRIPE_SETUP.md`.
- Buying: Profile -> "Lifetime access ($34)" (shown only once the gate is on). Admin -> Overview -> "Lifetime sales ($34)" lists purchases (capture, cancel, refund, give free).
- Code: `server_code/Lifetime.py`, `client_code/lifetime.py`, `Dialogs/LifetimeOffer`, `Dialogs/LifetimeSales` (shared, from APP_MAKER/template-forms: don't edit here), `server_code/lifetime_config.py` (this app's free and paid lists), tables `lifetime_purchases` + `app_settings`.

## Setting it up in Anvil (once)

1. Anvil editor: **Create app → Clone from GitHub**, paste `https://github.com/arkulinskis/aiexpert`.
2. Check the **Users** service (email + password, Continue with Google, sign-up on).
3. Accept the **Schema Mismatch** alert with **"The schema of the source code is correct"**.
4. Run it, sign up with the admin email first, then **Publish**.

<!-- libraries:start -->
## Libraries and outside services

What this project uses besides its own code. Generated by `APP_MAKER/tools/libraries.py`; to change it, edit `APP_MAKER/libraries/catalog.py` and re-run the script.

| Name | How it gets in | Used here for |
|---|---|---|
| [Google Fonts](https://fonts.google.com) | Loaded from a CDN | Hanken Grotesk, JetBrains Mono, Schibsted Grotesk |

**Built into the browser:** localStorage, Clipboard.

**Anvil platform:** Anvil, Anvil Data Tables, Anvil Email, Anvil JS bridge (anvil.js), Anvil Secrets, Anvil Users, Anvil Google service, Anvil HTTP, Anvil timezones (anvil.tz).

**Build and test tools (not shipped):** axe-core, Node.js, Headless Chrome (DevTools Protocol), PyYAML.

<!-- libraries:end -->

## Working on it

See `.claude/skills/aiexpert/SKILL.md`. In short:

```
python tools/check.py                    # Anvil's validator, JS syntax, asset hashes, server tests -> ALL CHECKS PASSED
python -I tools/ui_test.py               # the real app in the Anvil App Server (Docker) driven by headless Chrome
python -I tools/ui_test.py --shots DIR   # + screenshots of every page (desktop/phone, light/dark, guest/member)
git push origin master                   # deploy
```

## Project layout

```
client_code/    startup.py, router.py, state.py, auth.py, legal.py, ax.py (helpers over the JS engines)
                Layouts/Shell; Pages: Landing, Auth, Home, Tracks, Module, Study, Challenge, Exam, Credentials, Certificate,
                Verify, Cases, Library, Labs, Plan, Profile, Admin; Components: Hero, Pipeline, LabStage, Drill, Rubric,
                Certificate, Seal, Ring, Bar; Items/* (cards and rows); Dialogs/LinkBox
server_code/    content_core.py (LLM Foundations), content_context/rag/agents/evals/security/ops.py (the programs),
                content_cases.py (incident files), content_library.py (the Library), Curriculum.py, Learning.py, Exams.py,
                Credentials.py, Labs.py, Plan.py, Accounts.py, Admin.py, DemoData.py, Feedback.py, common.py, SchemaCheck.py
theme/assets/   app.css (tokens + pages + role layer), ax-kit.js (schematics, pipeline hero, stamp, certificate, ring,
                confetti), ax-labs.js (the five labs), app-kit.js, icons.css (generated), theme.css (spinner), icon.svg + PNGs
tools/          check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/ (flow, phone, admin, exam, a11y, design, seed)
```

## Content rules

- Every factual claim is tied to a source listed in the module or incident file (checked Nov 2026). Where reports
  disagree, the text says "about" or "reported", or leaves the number out.
- No vendor prices in the content (they change); the cost lab uses clearly labelled, editable example prices.
- The Library links only to originals (authors, publishers, arXiv, official docs). Paid books are marked Paid and
  linked to the publisher; nothing is hosted.
