---
name: aiexpert
description: Context, workflow and recipes for AI Expert (folder aiexpert), the user's Anvil app built as native Anvil Forms (Python + HTML templates, a layout, custom components, RepeatingPanels). AI Expert is a free AI-engineering training and certification site (9 programs, worked examples, drills, labs, incident files, exams, verifiable certificates, study plans). Load this before any feature request, bug fix, restyle, content change or deploy for this app.
---

# AI Expert: working on the app

**What it is:** free training + certification for AI engineers, built around one idea from an Instagram reel the user
liked: the gap between a *demo* (chunk-embed-vector DB RAG, "LLM in a loop" agents, prompt tricks) and *production*
(hybrid search + rerank + retrieval evals, scoped tools + explicit state, context + data + evaluation). Core loop per
module: read a sourced briefing -> drill (recall cards + "Demo or production?" calls, Leitner boxes) -> production
challenge with a rubric -> module complete; a program's final exam issues an `AIX-...` certificate; Foundations + 3
specialist certificates = AI Architect. Around it: Daily 5 (#daily, public), 11 in-browser labs, interview rooms (#interview), projects (#project, public #work/<code>), teams (#team), incident of the month (#month), papers (#papers), a freshness ledger (#fresh), the Library (93 resources), 21 incident files,
week-by-week study plans. The engine (Learning/Exams/Credentials, Drill/Rubric components) was ported from C-Suite Coach
(csuitecoach-forms); the content, look, labs, Library and plans are new.

**Where it lives:**
- Folder `C:\Users\arkvi\Documents\CLAUDE\aiexpert\` = the git clone of **github.com/arkulinskis/aiexpert**, branch `master`.
  "git" layout: the folder *is* the Anvil app. Anvil pulls master; pushing is the deploy. Live: not yet (waiting for the user's Anvil clone).
- Made from `C:\Users\arkvi\Documents\CLAUDE\APP_MAKER\template-forms` (native Anvil Forms, Nov 2026). Anvil's own agent
  skills describe the same model: `client-forms`, `data-models`, `server-code`, `client-modules`, `anvil-yaml`
  (github.com/anvil-works/anvil-agent-references; see APP_MAKER/ANVIL_NOTES.md, "Native Anvil Forms").
- **README.md** lists every feature. Keep it up to date.

**What the user wants:** "Production Manual" (chosen 2026-11-08): calm, precise engineering handbook. Paper white
#F6F7F9, ink #12161C, deep signal green #0B6E5B (actions/progress), vermilion #E4572E (risk/gates, the one accent); dark
#0F1317 with green #3DBE9C. Schibsted Grotesk headings, Hanken Grotesk body, JetBrains Mono only for codes and numbers.
10px radius, hairlines, soft offset shadows, line schematics (AX.fig) instead of photos. The landing's one authored moment
is The Line (a 3D AI system you can break; the pipeline slider sits further down). The course stays free; $39 once for extras. Facts must be source-checked (same rule as Marguru). Claude assumes
details and builds; Claude deploys. Mobile-first: every page must fit 390 px. Light and dark.

## Workflow for any change

1. `git pull --ff-only` (Anvil commits "Edited ..." when the user changes something in the IDE; read those commits).
2. Edit: a page's template and Python side by side (`client_code/Pages/X/form_template.html` + `__init__.py`).
3. `python tools/check.py` (no -I) -> **ALL CHECKS PASSED**: Anvil's validator (`anvil validate`, type-checks every
   template and Python file against Anvil's API), JS syntax, asset hashes (`tools/assets.py`), server tests.
   Needs the Anvil CLI once: `npm install -g @anvil-works/anvil-cli`.
4. `python -I tools/ui_test.py` (Docker Desktop running) -> **ALL UI TESTS PASSED**: the folder runs as-is in the
   open-source Anvil App Server (container `aiexpert-dev`) and headless Chrome walks tools/ui/flow.js, phone.js
   (true 390 px, no sideways scroll), admin.js and a11y.js (axe-core WCAG 2.2 AA on every page, light + dark, plus
   keyboard checks). Client edits show on reload; server edits need `--restart`. `--only a11y.js` runs one script.
   `--shots DIR` = screenshots of every page, desktop + phone, light + dark, guest + member: Read them.
5. Commit only your files as arkulinskis with the Co-Authored-By line; `git push origin master`.
   New tables/columns: tell the user to accept the **Schema Mismatch** alert ("The schema of the source code is correct").

## Architecture

```
anvil.yaml                 startup: module `startup`; db_schema; services; head_html (fonts, Prepsto, theme assets with ?v=)
client_code/
  startup.py               get_me, Privacy & Terms kit, router.start()
  router.py                PAGES (who may open each page), NAV (main menu), _form (page -> Form), go/href/replace
  state.py                 me(), call() (expected {"ok": False} -> toast + None), toast(), store, set_attr, dates
  auth.py                  sign in / up / reset / Continue with Google / sign out
  legal.py                 Privacy & Terms (installed from APP_MAKER/legal-kit; don't edit here)
  Layouts/Shell            header + account menu + footer + phone tab bar; slot "content"; refresh(page)
  Pages/                   Landing, Auth, Home (EXAMPLE), Profile, Admin (overview, feedback, users, demo data)
  Components/              custom components (Initials = the example); wrap any JS engine here
  Items/                   RepeatingPanel item templates: NavLink, ItemCard (EXAMPLE), FeedbackRow, UserRow
  Dialogs/                 dialog Forms for alert(): AddItem (EXAMPLE)
server_code/               common.py (C.*), Accounts, Admin, DemoData, Feedback, ExampleItems (EXAMPLE), SchemaCheck
theme/assets/              app.css (tokens + pages + the role layer), icons.css (generated), app-kit.js, theme.css
                           (loading spinner), icon.svg + PNGs (tools/make_icons.py)
tools/                     check.py, assets.py, build_icons.py, make_icons.py, ui_test.py + ui/, live/drive.mjs, testing/
```

## How things are done here

- **Page** = `client_code/Pages/X/` with `<anvil-form layout="AI_Expert.Layouts.Shell"><anvil-block slot="content">`
  and `class X(XTemplate)` taking `args=()` (the URL parts after `#x/`). Register it in router.py: `PAGES`, `_form`,
  and `NAV` if it belongs in the menu (max 4). Add its address to tools/ui/phone.js and its journey to flow.js.
- **The layout is reused between pages** (open_form keeps the Shell when the layout matches): anything in the Shell
  that depends on the user or the page goes in `Shell.refresh(page)`.
- **Navigation** = plain `<a href="#page">`; in code `router.go("page", arg)`; build links with `router.href`.
- **Static copy** = plain HTML in the template. **Text that changes** = a `Label` (role for the look).
- **Actions** = Anvil `Button` + `@handle("name", "click")`, roles `["btn", "btn-primary", "ic-plus"]`. Button roles
  are aliases of `.ui-btn` in app.css: `btn-primary`, `btn-ghost`, `btn-danger` + `btn-solid`, `btn-sm`, `btn-lg`,
  `btn-icon`, `btn-block`. Icons: role `ic-<name>` on Buttons/Links, `<i class="ic ic-<name>">` in HTML
  (names in app-kit.js `UI.ICONS`; add one there and run tools/build_icons.py).
- **Inputs** = TextBox / TextArea / DropDown / CheckBox (styled by app.css through `.ui input`, `.ui textarea`).
  Read `.text` / `.selected_value` / `.checked`; `pressed_enter` for Enter.
- **Plain HTML that changes** = `anvil:name="x"`, then `self.x.visible`, `self.x.classes["on"] = ...`,
  `self.x.style[...]`; attributes with `state.set_attr(self.x, "href", ...)`. Native clicks:
  `anvil:on-dom:click="self.x_click"` + `def x_click(self, event)`.
- **Lists** = `RepeatingPanel` + an `Items/` Form; never build repeated HTML strings. Bind fields in the item template
  (`bind:text="self.item['title']"`). Grid/flex CSS goes on the panel's items container: `.anvil-role-<role> > div`.
  Item -> page: `self.parent.raise_event("x-something", ...)` + `panel.add_event_handler("x-something", ...)`.
  Role `contents` lets a panel's items join the surrounding grid.
- **Dialogs** = a Form in `Dialogs/`, `alert(Form(...), buttons=[], role="app-dialog")`; it closes itself with
  `self.raise_event("x-close-alert", value=...)`. Yes/no: `confirm(text, title=..., buttons=[("Cancel", False), ("Delete", True)])`.
- **Toasts** = `state.toast(msg, "ok" | "error")` (Anvil Notification with roles).
- **Server calls** = `state.call("fn", ...)` for normal flows (expected `{"ok": False, "error"}` -> toast, returns None);
  a page that shows a friendly state instead (not found, private) calls `anvil.server.call` and checks `ok` itself.
  Server functions: `@anvil.server.callable(require_user=True)`, `C.require_user()` / `C.require_admin()`, ownership
  checks, return plain dicts (`C.ok(...)` / `C.fail("...")`), never other people's emails. Tables are `client: none`.
- **JavaScript** only for engines Python is too slow for (canvas, SVG drawing, WebGL, audio, maps, PDF): put it in
  `theme/assets/<name>.js`, load it in head_html (then `python tools/assets.py`), wrap it in one Python module
  (`from anvil.js import window`) and/or a `Components/` custom component. Little Hero Books is the worked example.

- **Accessibility (WCAG 2.2 AA, the legal bar; 2026-11-04)**: tools/ui/a11y.js runs axe-core on every page (light +
  dark, guest + member) and fails on serious problems; add new pages to its PUBLIC/MEMBER lists. The rules:
  - Text colours reach 4.5:1 on every surface: check new tokens (`--c-faint`, `--c-accent` used as text, status
    colours on their `-soft` fills). Text on good/bad/warn fills is `var(--c-on-status)` (white light, ink dark).
  - Every field has a name: wrap it in `<label class="ui-field"><span>Caption</span>...</label>`, or
    `state.set_control_attr(box, "aria-label", "...")` when the caption isn't a label (set it AFTER `.items` on a
    DropDown: Anvil rebuilds the select). Name/email/phone/password get `autocomplete` (set_control_attr).
  - The page's title Label is a heading: `state.heading(label, 1)` (one per page; Labels render as divs).
  - Toggle buttons say they're on: `.ui-seg` buttons get aria-pressed from the "on" class automatically (app-kit.js);
    elsewhere `state.set_control_attr(btn, "aria-pressed", ...)`. Never `role="tablist"` without real tabs.
  - Messages that appear are read out: roles msg-error/msg-note get role alert/status automatically; other changing
    Labels: `state.live(label)`. Hidden text just for screen readers: Label role `sr`.
  - When a click redraws a RepeatingPanel, keep the keyboard's place: give the item's button a `data-key` and call
    `state.refocus(panel, key)` after the event (PlanPlate's Items/Chip). Buttons have no `.focus()`: `state.focus(btn)`.
  - Images: content images get real alt text (photos: their caption); decorative ones `alt=""`; a Button icon image
    is set to alt="" automatically. Hidden anti-spam fields: `tabindex=-1`, `autocomplete=off`.

- **Design kit (2026-11-05)**: `APP_MAKER/design/README.md` is the bar for every visual change (craft floor, the
  "AI-made" tells, motion rules, worst-case data). app.css carries its CSS between `design-kit:start/end` (easing and
  duration tokens, browser surfaces, text wrapping, press feedback, gentle reduced motion): every transition uses
  `--ease-*` / `--dur-*`, no `ease-in`, no `transition: all`, no eyebrow labels, no gradient text. Checks:
  `python -I APP_MAKER/tools/design_check.py aiexpert` (source; check.py prints its summary) and tools/ui/design.js
  (rendered, desktop + phone, inside ui_test.py; add new pages to its PUBLIC/MEMBER). Deliberate exceptions:
  `design-ok: <rule>` comment on the line.

## App recipes

- **Content** lives in server_code/content_*.py (one file per program; content_core.py = track id "core"; programs 8-9
  added 2026-11-28: content_data.py = "adt", content_product.py = "prd"). Module shape:
  id, title, minutes, fig, lab (optional), summary, briefing[], do[], dont[], cases[], cards[(q, a, note)],
  calls[(statement, is_production, why)] (exactly 3), example{title, steps[], code, lang} (worked example, shown on
  #module), challenge{id, title, fig, situation, ask, model, rubric[]}, sources[]. The first 28 modules get their worked
  examples and 2 extra cards each from content_practice.py (WORKED, MORE_CARDS; merged in Curriculum._add_track, new cards
  append as c7/c8 so progress ids never shift). test_server.py checks counts (36 modules x 11 items, >= 8 cards, a worked
  example with >= 4 steps), case ids, lab ids and sources. Never quote vendor prices. A new program: content file + import
  and PACK list in Curriculum.py, Plan.ORDER, a fig in ax-kit.js FIGS + ax.TRACK_FIG, counts in tests/flow.js/landing/SEO.
- **Incident files**: content_cases.py (role = engineering area tag; tone exemplary/cautionary/mixed). Keep claims modest.
- **Library**: content_library.py tuples (id, title, by, kind, cost, url, tracks incl. "start", why). Link originals only.
- **Labs** (11: broken, review, bench, system, cost, chunk, retrieval, judge, traces, agent, perms): Labs.LABS (server list) + theme/assets/ax-labs.js,
  ax-nd.js (system, agent, perms) and ax-r2.js (broken, review, bench, second part of cost) (`AX.lab(el, id, onDone)`); test the maths in Node with
  `AX.labTest` (see the retrieval numbers in README). A new lab: add both, a module `lab` field, and flow/a11y entries.
- **Labs that need the server** (broken, review, bench): `AX.lab(el, name, onDone, dataJson, ask)`. The engine calls `ask(name, args)` -> LabStage raises
  `lab_ask` -> Pages/Labs calls the server (allowlist `ASK`) -> `stage.reply(name, value)`. First data comes with get_lab (`data`).
- **Broken systems**: content_broken.py (causes, settings, visible + hidden tests, `GOOD` = the settings that pass everything) and `AX.sim` in ax-r2.js. After a
  change compare every combination with tools/testing/twin.js (JSON {labs} on stdin). Hidden tests, causes and debrief leave the server only after a
  hand-in; the browser runs the simulation, the server decides by `GOOD`, so nothing from a learner is executed.
- **Code reviews**: content_reviews.py, `grade` on the server; the sample is `ticket-summary`. Keep some that are fine.
- **Prices** (content_prices.py): the only vendor prices in the app. Read each provider's page again, then move CHECKED.
- **Papers** (content_papers.py): open the paper first; `read` is "full" or "abstract" and the page says which.
- **Team report**: Team.report is the one function behind preview, own view and manager view. Add nothing to it that a person can't see first.
- **Transactions**: every writing call is `@tables.in_transaction` and starts with `C.lock(C.require_user())`, so two tabs of one person queue up; no nested
  transactions, Stripe calls outside. A project stage carries `rev`: a stale save is refused, never merged.
- **The Line / system formula** exists twice: `AX.sys` in ax-nd.js and its twin in Systems.py. Change both; test_server.py compares
  them on 200 random designs through Node. Choosing a ready-made preset never counts as reaching the goal.
- **Interview rooms**: content_interviews.py (topics with words to match, `critical` ones carry why/twist/look). Broad words
  lose ties (`TIES` in Interview.py). The model answer leaves the server only at the debrief.
- **Nothing is revealed before the learner writes**: `K.challenge_public` has no model or rubric; `reveal_challenge` / `reveal_exam`
  store the answer and return `K.marking`. Keep that for anything new.
- **Names**: anything another person can see uses `C.typed_name(user) or C.NO_NAME`, never `C.name_of` (it can use the email).
- **Freshness** (content_freshness.py): change a fact -> open the source that day, update FACTS + CHANGES. LINKS_OPENED only
  after opening every link. Never move a date because a file was edited.
- **Lifetime access**: gates live on the server through the lifetime kit; settings in lifetime_config.py. Off without the
  Stripe secret. Never gate programs, exams, certificates, verify links or labs.
- **Schematics**: `AX.fig(name)` specs in ax-kit.js FIGS (nodes on a 400x225 grid, kinds b/a/g); the Hero component and
  cards call `ax.fig(name)`.
- **Daily 5**: server_code/Daily.py (`pick(day)` = fixed LCG shuffle of every advice item, 5 a day from EPOCH
  2026-11-20; crowd % from daily_stats only at >= 5 plays; members' runs in daily_runs, +10 XP once; reads guarded so it
  plays before the schema is accepted). Page Pages/Daily; guest streak in localStorage `ax-daily` (JSON string via
  state.store_get/set). Adding calls reshuffles the order: fine, but it changes which five a day shows.
- **Evidence on certificates**: Credentials.py `evidence_public` (in get_credential, never for revoked), 
  `get_evidence_options` / `save_evidence` (owner only; attempts must be the caller's and from the credential's track;
  project URL https only, <= 300; note <= 140). Client: Dialogs/EvidencePicker, Items/EvidenceCard, Pages/Certificate
  (`#certificate/<code>/evidence` opens the picker). Demo: Tomás's AIX-EVL-2026-B6YV4M + AIX-ARC-2026-D9RV3C (Admin ->
  Demo data -> reload to see it on an app whose demo was loaded before 2026-11-20).
- **Plans**: Plan.py (ORDER per goal, JOB_ORDER per job, skip checks from content_checks.py, MODULE_EXTRA minutes, WARMUP per background); stored on users.plan.
- **Architect rule**: Curriculum.FELLOW_NEED (3) + Exams.maybe_fellow.

## Recipes

- **New table or column:** `db_schema` in anvil.yaml (same shape as the existing tables, `client: none`), then add it
  to server tests. Deploy, then the Schema Mismatch step. Personal data -> the legal kit (below).
- **New server function:** in a server module + tests in tools/testing/test_server.py (happy path, bad input,
  someone not allowed; public ones in `PUBLIC`).
- **Demo content:** DemoData.py (`is_demo=True`, `DEMO_TABLES`, children first).
- **Restyle:** tokens at the top of app.css (light and dark blocks), fonts in head_html, the spinner in theme.css
  (`python -I APP_MAKER/tools/loaders.py apply aiexpert <preset>`), `LEGAL_THEME` in startup.py.
- **Icon:** edit theme/assets/icon.svg, `python -I tools/make_icons.py`, then `python tools/assets.py`.

## Gotchas

- The local App Server (1.18) lags hosted Anvil: no `HtmlComponent.attrs` (use state.set_attr), `Notification(role=)`
  raises (state.toast falls back), notifications are `.anvil-alert[data-notify]`, components are wrapped in
  `<anvil-dropzone>` (app.css: `display: contents`). app.css styles both. Test on hosted Anvil too for big changes.
- A container with `anvil:name` sits in an `<anvil-dropzone>`, so a CSS child selector (`.box > section`) misses it: add `.box > anvil-dropzone > section`.
- Anvil's alert() without `large=True` is a 300 px modal: our role `app-dialog` widens it.
- Headless Chrome: Anvil's service worker breaks reused profiles (drive.mjs bypasses it); phone width needs device
  emulation (`MOBILE=390,844`), windows can't go below ~500 px.
- `require_secure_passwords` rejects leaked passwords: tests use random ones.
- Heredocs in the Bash tool mangle quotes: write files with the Write tool.
- A script's `el.focus()` doesn't always match `:focus-visible`, so tests check focus rings through the CSS rules,
  not computed styles. Never put `outline: none` on `input:focus` without `:not([type=checkbox]):not([type=radio])`.
- Never write Anvil's theme-colour token pattern (percent, `color:`, name, percent) in theme.css.

## Privacy & Terms (legal kit)

From `C:/Users/arkvi/Documents/CLAUDE/APP_MAKER/legal-kit`: change `apps/aiexpert.json`, then there
`python -I build.py aiexpert && python -I install.py aiexpert` (writes theme/assets/legal-kit.js,
client_code/legal.py, server_code/legal_server.py and the head_html tag), then `python tools/assets.py` and deploy.
Sign-up keeps the tick box (`legal.consent_field()` in Pages/Auth). Feedback = Prepsto only ("Submit feedback").
- Client and server modules share ONE Python package: a server module can't have the same name as a client
  package or module (server `Items.py` + client `Items/` = "Cannot resolve imported module"). The template's example
  server module is `ExampleItems.py` for that reason.

## Recorded lessons
`#audio` (Pages/Audio) and the bar on lesson pages (Components/RecordingBar) play the course read aloud, from the private Cloudflare bucket `yourupskill-voice`.
The paywall (server_code/Recordings.py) is ALWAYS up, also before a Stripe key exists: only the free sample plays without a purchase. App Secret `voice_key`.
Shared files: edit them in APP_MAKER/new-dawn/kit/voice and run `voice_rollout.py apply`, not here. `recordings_data.py` is generated. After changing course text: course-voice/run.py, media/voice/voice_r2.py upload, `voice_rollout.py data`.
Test: `python tools/testing/test_recordings.py`.

## First principles
`#principles` (Pages/Principles) and the strip on lesson pages (Components/PrincipleStrip): the few principles of this field, the rule sold in place of each, a sorting drill, and which principle every lesson trains.
Texts: APP_MAKER/principles/content/aiexpert.json, never `content_principles.py` (generated). Shared files: APP_MAKER/principles/kit. Every text there is also recorded, so after a change follow the steps at the top of APP_MAKER/principles/rollout.py.
A new lesson needs a line under `pages`. Test: `python tools/testing/test_principles.py`.
