# PROMPTS.md: AI Session Log

A chronological log of every AI session used to build Watchparty. **Add a new entry at the bottom after every session**, as `CLAUDE.md` requires.

## How to record a session

- **One entry per session.** A session is one distinct task or request, such as one skill run or one requested deliverable. Several sessions can happen in the same chat; give each its own number.
- **Number sessions in order** (Session 1, 2, 3…) and never renumber old entries.
- **Record only what happened.** If a prompt wasn't saved word for word, write "Summary:" and paraphrase it. Don't invent details.
- **Never record secrets** (API keys, tokens, passwords). Write "[redacted]" instead.

### Entry template

```markdown
## Session <N>: <YYYY-MM-DD>: <short title>

- **Claude skill used:** <skill name, e.g. /implement, or "None">
- **Purpose:** <why this session was run>
- **Prompt:** <exact prompt, or "Summary: …">
- **Work completed:**
  - <what was built, researched or decided>
- **Files created or modified:**
  - <path>: <created / modified>
- **Important decisions:**
  - <decision and short reason>
- **Problems encountered and solutions:**
  - <problem>, then <how it was solved> (or "None")
- **Commit:** <hash and message, or "Not committed">
```

---

## Session log

> **Note on history:** Sessions 1–10 all happened in one Claude Code conversation on 2026-12-10. They're split into separate entries by request. Anything done before that conversation isn't recorded here, for example setting up the `.claude/skills/` folder; its history isn't available to the AI.

## Session 1: 2026-12-10: Create .gitignore

- **Claude skill used:** None
- **Purpose:** Set up version control exclusions before any code exists.
- **Prompt:** Summary: create a `.gitignore` for a Django project that may also use Node.js tooling. Exclude virtual environments, Python caches, environment files, local databases, `node_modules` and build output, but not source code, documentation, tests or required configuration. A follow-up prompt asked to commit it.
- **Work completed:**
  - Wrote `.gitignore` covering Python, Django, secrets, Node.js, editors, operating-system files and `.claude/settings.local.json`.
- **Files created or modified:**
  - `.gitignore`: created
- **Important decisions:**
  - `.env` files are ignored, but `.env.example` and `.env.sample` are allowed.
  - Only Claude's local settings file is ignored, not the shared `.claude/skills/`.
- **Problems encountered and solutions:** None.
- **Commit:** `11876b9`, "Add .gitignore for Django and Node.js project"

## Session 2: 2026-12-10: Technical research

- **Claude skill used:** `/research`
- **Purpose:** Answer nine technical questions before planning: anime data, models, authentication, friendships, collaborative lists, watch groups, TMDB, HTMX, testing.
- **Prompt:** Summary: research the technical requirements for an entertainment tracking and social app (Django, HTMX, TMDB, a database for accounts, watched lists, friends, collaborative lists and watch groups). For each question, document sources, findings, a decision and the reason. Save to `RESEARCH.md` and don't implement anything.
- **Work completed:**
  - A background agent researched official documentation (Django, TMDB, htmx, django-htmx, AniList, pytest-django, coverage.py, httpx/requests) and wrote `RESEARCH.md` with all nine sections and an open-questions list.
- **Files created or modified:**
  - `RESEARCH.md`: created
- **Important decisions:**
  - TMDB only for anime in the first version.
  - Custom user model before the first migration.
  - Plain-Python permission helpers instead of a permissions library.
  - Server-side TMDB client with caching.
  - django-htmx partials.
  - Django `TestCase` with TMDB mocked.
- **Problems encountered and solutions:**
  - **AniList docs** returned HTTP 403, so the agent used AniList's official GitBook docs instead.
  - **Jikan and Kitsu docs** loaded but had no readable content, so they were recorded as unverified.
  - **htmx 4 details** couldn't be read, so the decision was to stay on htmx 2.
- **Commit:** Committed after Session 3 (see below).

## Session 3: 2026-12-10: Review and finalize RESEARCH.md

- **Claude skill used:** None. The prompt was pasted instructions, and a web-fetch agent verified facts.
- **Purpose:** Make sure every question had a sourced answer and a firm decision, and resolve anything that would block implementation.
- **Prompt:** Summary: the user said that using TMDB as the only API sounds good, and that the project isn't for commercial use. They then pasted instructions: review `RESEARCH.md`, check that every question has sources, findings and an explicit decision, resolve important open questions with more research, don't add unnecessary technologies, then summarize the final decisions and confirm the file is complete. A follow-up prompt asked to commit `RESEARCH.md`.
- **Work completed:**
  - Verified with official documentation:
    - Django 6.1's supported Python versions;
    - its minimum SQLite version;
    - the htmx version bundled by django-htmx;
    - that `UserCreationForm` must be subclassed for a custom user model.
  - Tested the order-independent friend-pair rule (`Least`/`Greatest`) on local Django 6.1 / SQLite 3.50.4 with throwaway code.
  - Added a final technology stack table and a review table of resolved questions.
- **Files created or modified:**
  - `RESEARCH.md`: modified
- **Important decisions:**
  - SQLite only.
  - `httpx` rather than `requests`.
  - Exactly three packages: django-htmx, httpx and coverage.
  - No episode-level tracking.
  - Declining a request or unfriending deletes the row.
  - Group invites limited to friends.
  - The TMDB token goes in an environment variable.
  - The project is non-commercial, as the user confirmed.
- **Problems encountered and solutions:**
  - Importing Django to inspect it failed without settings, so the check used `settings.configure()` in a scratch script.
- **Commit:** `5698a6d`, "Add technical research and final technology decisions"

## Session 4: 2026-12-10: Write the PRD

- **Claude skill used:** `/to-prd`
- **Purpose:** Turn the research and conversation into a product requirements document.
- **Prompt:** `/to-prd` with no extra text.
- **Work completed:**
  - Wrote the PRD with a problem statement, solution, 52 user stories, implementation decisions, out-of-scope items and notes.
- **Files created or modified:**
  - `prd/entertainment-tracker.md`: created
- **Important decisions:**
  - Some stories filled gaps the research implied but never stated: leaving a group, removing members, renaming and deleting lists, item notes, and a title detail page. These were flagged to the user.
- **Problems encountered and solutions:**
  - No original project description existed in the repo. The PRD was built from `RESEARCH.md` and the conversation.
- **Commit:** `e902896`, "Add PRD for Watchparty entertainment tracking app" (committed after Session 5).

## Session 5: 2026-12-10: Design interview and dashboard prototype

- **Claude skills used:** `/grill-me`, then the `prototype` skill's UI branch.
- **Purpose:** Settle the dashboard's design decisions, then build three layout options to compare.
- **Prompt:** Summary: run `/grill-me` to build a working UI prototype of the main dashboard (navigation, search, recently watched, personal lists, friends and shared titles, collaborative lists, watch groups). It should be modern and clean, use realistic sample data and have no backend, with a summary saved to `PROTOTYPE.md`. Follow-up prompts asked to commit the prototype and the PRD, and to open the prototype.
- **Work completed:**
  - Eleven design questions answered by the user:
    - the PRD and `RESEARCH.md` count as the requirements;
    - three versions;
    - dark theme;
    - real TMDB posters;
    - desktop only;
    - interactions faked in the browser;
    - friend cards;
    - the section layout;
    - expandable group cards;
    - six navigation links;
    - the app name "Watchparty."
  - Looked up poster paths for 33 real titles through the TMDB API.
  - Built one HTML file with three versions (A "Control Room," B "Marquee," C "Ledger"), a version switcher and a state panel.
  - Verified it with headless Chrome screenshots and automated interaction checks.
  - Wrote `PROTOTYPE.md`.
- **Files created or modified:**
  - `prototypes/dashboard.html`: created
  - `PROTOTYPE.md`: created
- **Important decisions:**
  - Status pills, type tags and "+ List" buttons are the shared building blocks.
  - The group grid uses colored dots.
  - Lists the user can only view are read-only and left out of the add menu.
- **Problems encountered and solutions:**
  - **The API key:** the user pasted a TMDB API key [redacted] in chat. It was used only on the command line during the build and never written to any file, which was confirmed with a search.
  - **The TMDB logo:** the logo page blocks automated downloads, so the prototype uses a placeholder and the official logo is a follow-up.
  - **Console encoding:** a Windows console encoding error happened while printing titles. The data had already been saved, so output was re-read with UTF-8.
  - **Layout bugs:**
    - Version B showed an empty strip, because a CSS rule was more specific than the rule hiding it; fixed.
    - Version A's grid had gaps; groups were made full width.
  - **The test harness:**
    - its iframe didn't reload when only the URL's `#` part changed;
    - top-level `let` state isn't on `window`.

    Both were fixed. 65 of 69 checks passed; the 3 failures were a test text-matching mistake caused by uppercase CSS, and the very next check proved the feature worked.
- **Commit:** `22ecd98`, "Add Watchparty dashboard UI prototype and summary"

## Session 6: 2026-12-10: Choose the dashboard direction

- **Claude skill used:** None
- **Purpose:** Record the user's chosen prototype version.
- **Prompt:** "Do version A the Control Room". A follow-up prompt asked to commit `PROTOTYPE.md`.
- **Work completed:**
  - Recorded Version A as the UI convention (sidebar layout, top-bar search dropdown, cards and tables, violet accent).
  - Marked the open questions that choice resolved.
- **Files created or modified:**
  - `PROTOTYPE.md`: modified
- **Important decisions:**
  - Version A "Control Room."
  - Friend requests and group invites sit inside their own sections.
  - Search results appear as a dropdown.
- **Problems encountered and solutions:** None.
- **Commit:** `656bdaa`, "Record Version A (Control Room) as chosen dashboard direction"

## Session 7: 2026-12-10: Requirements interview

- **Claude skill used:** `/grill-me`
- **Purpose:** Find missing information that could cause development problems: registration and profiles, search and lists, statuses, friends, privacy, shared history, collaborative lists, groups, the API, errors and validation.
- **Prompt:** Summary: interview me one question at a time, prioritizing the database, architecture, permissions and core functionality. Don't change files during the interview, and summarize the answers and remaining assumptions at the end. Follow-up prompts asked to update `RESEARCH.md` and the PRD, then commit them.
- **Work completed:**
  - 17 decisions made.
  - After the interview, both documents were updated.
  - Verified on local SQLite that case-insensitive unique usernames and list names work, and that the one-admin-per-group rule works.
  - Confirmed from the installed Django source that `UserCreationForm` already rejects usernames that differ only in capitals, while login matches exactly.
- **Files created or modified:**
  - `RESEARCH.md`: modified
  - `prd/entertainment-tracker.md`: modified (rewritten with 77 user stories)
- **Important decisions:**
  - **Privacy:** one setting, Friends or Only me. Groups always see shared-list statuses.
  - **Accounts:** username and password only. Usernames ignore capitals.
  - **Friends:** find people by exact username. Unfriending keeps memberships.
  - **Profiles:** read-only profile pages.
  - **Lists:** owners add friends directly. Names are unique per owner.
  - **Groups:** one admin, who can't leave. At most 20 members.
  - **Tracking:** `completed_at` is recorded. Completed and dropped titles can be rated, and ratings are kept through status changes. "In common" means both users completed the title.
  - **Account deletion:** users can't delete their accounts; admin deletion cascades.
  - **TMDB:** only search and detail pages call it.
  - **Search:** one view for the dropdown and the full page.
- **Problems encountered and solutions:**
  - **No original description:** `PROMPTS.md` and `REFLECTION.md` were empty, so there was still no original project description. The interview used the PRD, `RESEARCH.md` and `PROTOTYPE.md` as the requirements.
  - **The virtual environment:** inspecting Django revealed that the active environment is `..\django-test\.venv`, not this project's. The documents were corrected to say the project needs its own.
- **Commit:** `5acf86a`, "Update research and PRD with requirements interview decisions"

## Session 8: 2026-12-10: Implementation plan

- **Claude skill used:** `/prd-to-plan`
- **Purpose:** Divide development into small, independently testable phases that reach an MVP first.
- **Prompt:** Summary: turn the PRD into a detailed implementation plan using the PRD, `RESEARCH.md` and `PROTOTYPE.md`. Each phase lists its objective, features, tasks, files, models and migrations, dependencies, tests, browser checks, acceptance criteria and commit checkpoint, covering all five original workflows. Save as `IMPLEMENTATION_PLAN.md` and implement nothing. The user approved the proposed 13-phase breakdown ("feels good"), then said "yes" to syncing `RESEARCH.md` and the PRD with the plan.
- **Work completed:**
  - Wrote a 13-phase plan (0–12). The MVP is done at Phase 4.
  - It includes a shared architecture section: apps, models, a URL table, permissions, htmx conventions.
  - Updated `RESEARCH.md` and the PRD to match it.
- **Files created or modified:**
  - `IMPLEMENTATION_PLAN.md`: created
  - `RESEARCH.md`: modified
  - `prd/entertainment-tracker.md`: modified
- **Important decisions:**
  - **The shared-list link moved to the list side** (`WatchList.group`, `CASCADE`). Deleting a user bulk-deletes their groups without running each model's own delete code, so cleanup code on the group side could be skipped.
  - **Browse "All" tab:** TMDB's weekly trending titles; Movies and TV show popular titles.
  - **The five workflows** were taken from the user's first research request: accounts, watched lists, friends, collaborative lists, watch groups.
- **Problems encountered and solutions:**
  - **Where to save the plan:** the skill's default is `plans/` and it avoids naming files. The user's instructions (save `IMPLEMENTATION_PLAN.md` and list files) were followed instead.
- **Commit:** "Add implementation plan, CLAUDE.md, and session log" (Sessions 8–10 committed together)

## Session 9: 2026-12-10: Create CLAUDE.md

- **Claude skill used:** None
- **Purpose:** Give Claude permanent project instructions and development rules.
- **Prompt:** Summary: create `CLAUDE.md` from the PRD, `RESEARCH.md`, `IMPLEMENTATION_PLAN.md` and `PROTOTYPE.md`, covering 15 listed topics and nine development rules. These include: read the plan first, work only on the approved phase, use TDD, don't skip tests, verify in the browser, wait for approval, update `PROMPTS.md`, no secrets, no unrelated changes. Don't duplicate the PRD.
- **Work completed:**
  - Wrote `CLAUDE.md` with the rules, all 15 sections, the order in which the documents take precedence, and a checklist for finishing a phase.
- **Files created or modified:**
  - `CLAUDE.md`: created
- **Important decisions:**
  - Where the `/implement` skill conflicts with project decisions, `CLAUDE.md` overrides it:
    - `manage.py test` instead of pytest;
    - ruff isn't installed;
    - no push, because there's no Git remote;
    - the plan path is `IMPLEMENTATION_PLAN.md`.
  - A `PROMPTS.md` entry format was defined, because the file was empty.
- **Problems encountered and solutions:**
  - **No remote:** `git remote -v` showed none, so pushing to GitHub isn't possible yet. `CLAUDE.md` says not to push until a remote is added.
- **Commit:** "Add implementation plan, CLAUDE.md, and session log" (Sessions 8–10 committed together)

## Session 10: 2026-12-10: Set up this session log

- **Claude skill used:** None
- **Purpose:** Create the chronological AI session log, with a format and the sessions so far.
- **Prompt:** Summary: use `PROMPTS.md` as the chronological log of every AI session, with a clear format covering date and session number, skill, purpose, prompt, work, files, decisions, problems and solutions. Add past sessions from the available history without inventing anything, and update it after every future session.
- **Work completed:**
  - Wrote the format and Sessions 1–10, using the conversation and `git log`.
- **Files created or modified:**
  - `PROMPTS.md`: modified (it was empty)
- **Important decisions:**
  - Each distinct task in the shared conversation counts as its own numbered session.
  - Work done before that conversation is noted as unrecorded.
- **Problems encountered and solutions:** None.
- **Commit:** "Add implementation plan, CLAUDE.md, and session log" (Sessions 8–10 committed together)

## Session 11: 2026-12-10: Phase 0, project foundation

- **Claude skills used:** `tdd` (invoked), with the `/implement` steps followed as adjusted by `CLAUDE.md`.
- **Purpose:** Implement Phase 0 of `IMPLEMENTATION_PLAN.md`: project setup, custom user model and base layout.
- **Prompt:** Summary: begin implementation Phase 0. Read `CLAUDE.md` and `IMPLEMENTATION_PLAN.md` first, use the implement and tdd skills, and complete only the foundation phase. That covers Django setup, the database per `RESEARCH.md`, templates and static files, the base layout, htmx, initial navigation, environment variables and the development server. Follow TDD, run checks, verify in the browser, update `PROMPTS.md`, then explain the results and wait for approval. The first version of the prompt said "Phase 1"; the user corrected it to Phase 0.
- **Work completed:**
  - Created the project `.venv`, installed Django 6.1.4, django-htmx 1.29.0, httpx 0.29.0 and coverage 7.18.0, and pinned them in `requirements.txt`.
  - Created the `config` project and the `core` and `accounts` apps.
  - **TDD.** The user approved three behaviors and each test at RED, and each went red → green:
    1. the database rejects usernames that differ only in capitals;
    2. `get_by_natural_key` ignores capitals;
    3. the public pages render in the shared layout with htmx 2, the CSRF `hx-headers` and the exact TMDB notice.
  - **Other tests:**
    - the custom user model and the first migration;
    - privacy defaults to Friends;
    - capitals are kept;
    - the admin list, edit and password-reset pages;
    - the admin site rejects a lookalike username with a form error.
  - **Checks:** `check` and `makemigrations --check` are clean, and all 11 tests pass. Coverage is 100% for application code; the only uncovered lines are `asgi.py`, `wsgi.py`, `manage.py` and two fallback lines in a test.
  - **Browser:** ran `runserver`, confirmed `/`, `/about/`, the CSS and the htmx script return 200 and `/admin/` redirects to login, and checked headless Chrome screenshots of home and about.
- **Files created or modified:**
  - Created:
    - `requirements.txt`, `manage.py`;
    - `config/` (`settings.py`, `urls.py`, `asgi.py`, `wsgi.py`, `__init__.py`);
    - `core/` (`apps.py`, `views.py`, `urls.py`, `tests/test_views.py`);
    - `accounts/` (`models.py`, `managers.py`, `admin.py`, `apps.py`, `migrations/0001_initial.py`, `tests/test_models.py`, `tests/test_admin.py`);
    - `templates/base.html`, `templates/core/home.html`, `templates/core/about.html`;
    - `static/css/watchparty.css`.
  - Modified: `PROMPTS.md`.
  - Not tracked by Git: `.venv/`, `db.sqlite3`, `.coverage`.
- **Important decisions:**
  - **Secret key:** the secret key Django generated was removed. `SECRET_KEY` comes from `DJANGO_SECRET_KEY`, with a public development-only placeholder as the fallback. `DEBUG` comes from `DJANGO_DEBUG` (on by default) and `TMDB_TOKEN` from the environment.
  - **Hosts:** `ALLOWED_HOSTS` is `localhost` and `127.0.0.1`.
  - **Navigation:** the five navigation links for pages not built yet are dimmed and not clickable, as planned. No account menu yet; that comes in Phase 1.
  - **Removed scaffolding:** the default files from `startapp` that the plan doesn't use (`core/models.py`, `core/admin.py`, `core/migrations/`, `accounts/views.py`, single-file `tests.py`).
  - **The first migration:** `0001_initial` was regenerated during TDD to include the case-insensitive rule before it was ever applied or committed.
- **Problems encountered and solutions:**
  - **Migration cut off:** piping `migrate` into `head` cut it off partway, so `accounts.0001` showed as unapplied. Reran `migrate` without the pipe.
  - **Wrong URL name:** the admin password-reset URL name was guessed wrongly. Django's source shows it's `auth_user_password_change` even for custom user models, so the test was fixed.
  - **Muddled assertion:** the first draft of one admin test had a muddled assertion, replaced with a clear separate test before running.
- **Commit:** "Set up Django project, custom user model, and base layout" (approved by the user)

## Session 12: 2026-12-10: Phase 1, sign up, log in, log out

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner instead of pytest and ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 1 of `IMPLEMENTATION_PLAN.md`: accounts and access.
- **Prompt:** `/implement phase 1 and update PROMPTS.md when done`
- **Work completed:**
  - **TDD.** The user approved three behaviors and each test:
    1. **Login ignores capitals.** The test passed as soon as the login URL existed, because Phase 0's case-insensitive `get_by_natural_key` already provides it. To show the test can fail, I temporarily put back an exact-match lookup: the test failed (`None != '1'`), and passed again once the code was restored. The user approved keeping it with no new code.
    2. **Sign-up refuses lookalike usernames** with "That username is taken" and creates no user. RED, then GREEN through `Meta.error_messages` on `SignUpForm`.
    3. **Login is required by default** (using a test-only URL file with an ordinary page), while home, about, sign-up and login stay public. RED (200 ≠ 302), then GREEN with `LoginRequiredMiddleware` and `@login_not_required`.
  - **Built:**
    - the sign-up view (logs in, then redirects home);
    - Django's `LoginView` and `LogoutView` under `/accounts/`;
    - the login settings;
    - the sidebar account area: username and a POST logout menu when logged in, Sign up and Log in when logged out;
    - "Welcome back, {username}" on the home page;
    - form styles.
  - **Other tests:**
    - valid sign-up, an exact duplicate, mismatched and weak passwords, and that the form has only username and two passwords (no email);
    - a wrong password, and the default login redirect;
    - POST logout works and GET logout returns 405;
    - the sidebar shows the username's capitals and the logout form, or the logged-out links.
  - **Checks:** `check` and `makemigrations --check` are clean, all 25 tests pass, and application code coverage is 100%.
  - **Live check:** restarted `runserver` and ran the full flow with curl:
    - sign-up, then "Welcome back";
    - GET logout returns 405, and POST logout works;
    - lowercase login works;
    - a lookalike sign-up shows "That username is taken";
    - `/admin/` goes to the admin login page.

    I also took screenshots of the sign-up and login pages. The throwaway `BrowserCheck` user was deleted from the development database afterwards.
- **Files created or modified:**
  - Created: `accounts/forms.py`, `accounts/views.py`, `accounts/urls.py`, `accounts/tests/test_auth.py`, `accounts/tests/urls_login_required.py` (test-only), `templates/accounts/signup.html`, `templates/registration/login.html`.
  - Modified: `config/settings.py`, `config/urls.py`, `core/views.py`, `templates/base.html`, `templates/core/home.html`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions:**
  - **The error message:** the PRD's username message is set through the form's `error_messages` for the `unique` code, so exact duplicates and capitals-only lookalikes both get "That username is taken."
  - **Extra files beyond the plan's list:**
    - `static/css/watchparty.css`, for form and account-menu styles;
    - a test-only URL file, `accounts/tests/urls_login_required.py`.
  - **A link the plan didn't specify:** the login page links to sign-up, to match the sign-up page's link to login.
- **Problems encountered and solutions:**
  - **No RED for behavior 1:** it never went red because the behavior already existed from Phase 0. Instead of weakening the test or inventing work, a temporary-break check confirmed the test catches the bug. The user approved.
  - **Old code on the server:** the Phase 0 server ran without auto-reload and served old code, so it was stopped and restarted.
  - **A browser step that couldn't work as written:** the plan's step 4 ("a made-up protected URL redirects to login") can't work in Phase 1. Unknown URLs return 404, and `/admin/` uses the admin's own login. The test covers the redirect with a test-only page, and the user was told.
  - **A loose assertion:** one assertion allowed an extra `usable_password` field. The form's real fields were checked and the test was made exact.
- **Commit:** "Add sign up, case-insensitive login, and logout" (approved by the user)

## Session 13: 2026-12-10: Phase 2, TMDB client and search

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 2 of `IMPLEMENTATION_PLAN.md`: the TMDB client, live search dropdown, full search page and outage message.
- **Prompt:** `/implement phase 2 and update PROMPTS.md when done`. During the session, the user supplied their TMDB API Read Access Token [redacted] and asked for it to be put where it needs to go. They approved the TDD behaviors, and approved treating any unsuccessful TMDB response (including 401) as "unavailable."
- **Work completed:**
  - **The token:** stored only as the Windows **user** environment variable `TMDB_TOKEN`; it's not in any project file (checked). One call to TMDB's `/configuration` endpoint returned HTTP 200.
  - **TDD.** The user approved each behavior and each test, and each went red → green:
    1. **`search()`** drops people and returns simple title dictionaries (`media_type`, `tmdb_id`, `title`, `year`, `poster_path`, `is_anime`) plus paging.
    2. **TMDB failures:** a timeout, a connection error, 429, 500 and 401 all raise `TMDBUnavailable`.
    3. **One search view:** an htmx request gets only the dropdown fragment (at most 8 results and "See all results"), and a normal request gets the full page with paging.
  - **Built:**
    - `catalog/tmdb.py`:
      - the Bearer client, with a 10-second timeout and no retries;
      - the single `is_anime` rule;
      - search caching for 10 minutes, with failures not cached;
      - the image configuration, cached for 7 days;
      - logging of failure reasons.
    - The `tmdb_image` filter. It never contacts TMDB itself; it uses the cached configuration or TMDB's documented base URL, with a placeholder when there's no poster.
    - The search view, with `Vary: HX-Request`, empty-query handling, page-number handling and the outage message.
    - The top-bar search form: htmx `input changed delay:500ms`, a spinner and the dropdown, with no `hx-push-url`; Enter submits normally. The dropdown hides with CSS alone when it's empty or loses focus.
    - The shared `type_tag` partial.
  - **Tests:** 51 in total, all passing. Phase 2 adds:
    - the exact request (Bearer header and parameters), recorded with `httpx.MockTransport`;
    - the anime rule cases;
    - caching (ignores capitals, a different page means a different request, failures aren't cached, configuration is cached);
    - the image filter;
    - `Vary`, empty query, outage in both modes, and that a configuration failure doesn't hide results;
    - result rows, escaping of TMDB text, paging, a bad page number, and the search box (with no `hx-push-url`);
    - logged-out redirect.
  - **Offline proof:** the whole suite also passed with networking deliberately broken (a dead proxy). Only `catalog/tmdb.py` imports `httpx`. Application code coverage is 100%.
  - **Live check:**
    - **Dropdown and full page:** real results through curl. *Frieren* is tagged Anime with a poster that loads; *One Piece* paging works; an actor's name shows no people.
    - **Screenshots:** the dropdown and the full page, from headless Chrome driven by a throwaway DevTools script (the address bar stayed `/` while typing).
    - **Outage:** a second, temporary server with an invalid token showed the friendly message in both modes, and the log recorded `TMDB /search/multi returned 401`.
    - **Cleanup:** the temporary user was deleted afterwards.
- **Files created or modified:**
  - Created: `catalog/` (`apps.py`, `tmdb.py`, `views.py`, `urls.py`, `templatetags/catalog_tags.py`, `tests/test_tmdb.py`, `tests/test_views.py`, `tests/test_tags.py`), `templates/catalog/search.html`, `templates/core/partials/type_tag.html`.
  - Modified: `config/settings.py` (`catalog` and `TMDB_BASE_URL`), `config/urls.py`, `templates/base.html`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions:**
  - **Every unsuccessful TMDB response counts as "unavailable."** That includes 401 from a bad token, which wasn't on the plan's list; the user approved. The real reason is logged.
  - **`search()` returns the page numbers too** (`{"results", "page", "total_pages"}`), because the full page needs them for paging.
  - **The image filter never contacts TMDB**, which keeps the outage rule for every other page. The search view refreshes the configuration as an optional step that's skipped if it fails.
  - **Scope:** removed a forward-looking addition (handling the detail-response `genres` format in `is_anime`) to stay within Phase 2.
- **Problems encountered and solutions:**
  - **A design bug I introduced:** fetching the configuration inside the search `try` block made a configuration failure hide good results, and made a test try to reach the network. It's now a separate optional step. View tests patch `get_configuration`; behavior 3's test got a one-line setup patch with its assertions unchanged.
  - **Old server process:** the existing server process didn't have the new token, so it was restarted from PowerShell reading the user environment variable.
  - **`.env` file:** the secret scan found a `.env` file in the project root (created outside the session, holding `TMDB_API_KEY`). It's ignored by Git and was never committed, and the app doesn't read it. The user was told.
- **Commit:** "Add TMDB client and search dropdown with full results page" (approved by the user)

## Session 14: 2026-12-10: Phase 3, track a title

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 3 of `IMPLEMENTATION_PLAN.md`: tracking statuses, Stop tracking and the My Titles page.
- **Prompt:** `/implement phase 3 and update prompts`. The user approved the three TDD behaviors, three adjustments to the plan, and each test.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **`get_or_create_media_item`:** a stored title doesn't contact TMDB; a new title is created from TMDB's details; TMDB down raises `TMDBUnavailable` and creates nothing.
    2. **`set_status`:** the first click creates the `WatchEntry`, later clicks update the same entry, and the response is the updated pill.
    3. **My Titles:** moving a title to another status returns no row (so htmx removes it) plus the tab counts swapped in out-of-band.
  - **Built:**
    - **Models:** `catalog.MediaItem`, unique on (type, TMDB ID). `tracking.WatchEntry`, unique on (user, title), with the 1–10-or-empty rating check and an index on (user, status).
    - **TMDB:** `get_movie` and `get_tv`, cached for 24 hours. The anime rule now also reads detail-format `genres`.
    - **Endpoints:**
      - `set_status`: 400 for an invalid status, 404 for an unknown media type (URL pattern), POST only, and a friendly "Couldn't add this title right now" when TMDB is down for a new title;
      - `untrack`: deletes only your own entry, and on My Titles removes the row and updates the counts.
    - **The shared status pill:** a `<details>` menu of `hx-post` buttons with Stop tracking, no custom JavaScript, plus a small `tracking_tags` template tag.
    - **Search rows** show your status, looked up in one query.
    - **The My Titles page:** tabs with counts, `hx-push-url` tabs, rows and an empty state.
    - **Other:** the My Titles sidebar link is turned on, and there are admin pages for media items and watch entries.
    - **Styles:** for menus and tabs. The dropdown stays open while the mouse is over it, and open menus inside it flow inline so they aren't cut off.
  - **Tests:** 85 in total, all passing, including when run with networking cut off. Phase 3 adds:
    - model rules (duplicates, the rating range);
    - details mapping and caching;
    - set_status rules (400, 404, 405, outage, a stored title needs no TMDB, the browser can't supply title data, the same tab returns the row);
    - the login requirement;
    - untrack (only your own entry, removing the row on My Titles, POST only, the menu option appearing only for tracked titles);
    - My Titles (only your own entries, filtering, fallback, counts, the htmx fragment, `Vary`, push-url, empty state, the active sidebar link);
    - search statuses;
    - date edge cases and text labels.

    Application code coverage is 100%.
  - **Live check** with the real TMDB token, in headless Chrome driven by a throwaway DevTools script:
    - set *Shōgun* to Watching from the dropdown (the pill turned blue in place, the dropdown stayed open, the address stayed `/`);
    - tracked *Dune*, *The Bear* and *Frieren*;
    - on My Titles, moved *Shōgun* to Completed: the row disappeared, and the counts went from Watching 2 to 1 and from Completed 1 to 2;
    - on the Completed tab (the address updated), Stop tracking removed it;
    - each title was saved exactly once;
    - the temporary user and the titles it created were deleted afterwards.
- **Files created or modified:**
  - Created: `catalog/models.py`, `catalog/services.py`, `catalog/admin.py`, `catalog/migrations/0001_initial.py`, `catalog/tests/test_services.py`, `tracking/` (`apps.py`, `models.py`, `views.py`, `urls.py`, `admin.py`, `templatetags/tracking_tags.py`, `migrations/0001_initial.py`, `tests/test_models.py`, `tests/test_views.py`), `templates/tracking/my_titles.html`, `templates/core/partials/status_pill.html`, `templates/core/partials/status_error.html`.
  - Modified: `catalog/tmdb.py`, `catalog/views.py`, `catalog/tests/test_tmdb.py`, `catalog/tests/test_views.py`, `templates/catalog/search.html`, `templates/base.html`, `static/css/watchparty.css`, `config/settings.py`, `config/urls.py`, `PROMPTS.md`.
- **Important decisions (approved by the user):**
  - **Row removal on My Titles** swaps the row for the server's response, which is empty when the title moves tab, instead of using `hx-swap="delete"`. That way picking the same status keeps the row.
  - **The dropdown stays open while the mouse is over it,** so the updated pill is visible after a click. This is CSS only.
  - **The anime rule reads detail-format genres,** which is needed now for `get_movie` and `get_tv`.
  - **The search view looks up statuses from the `tracking` app** (catalog → tracking import), as the plan describes.
- **Problems encountered and solutions:**
  - **Behavior 1's first run errored instead of failing,** because the scaffolding called an unconfigured mock. The mock was given Dune's details from the start; the assertions were unchanged.
  - **A fragile test** assumed a database ID of 1, and was fixed to use the created object.
  - **Coverage gaps** in the text labels and date edge cases were filled with tests.
  - **Two "row not found" results in the browser check** were a bug in my script: redeclaring `const q` in the page stopped the box from being cleared. The snippet was wrapped in a function and the whole flow was rerun successfully.
- **Commit:** "Add title tracking with statuses and My Titles page" (approved by the user)

## Session 15: 2026-12-10: Phase 4, ratings, completion dates and the MVP dashboard

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 4 of `IMPLEMENTATION_PLAN.md`, completing the MVP: ratings, `completed_at` and the logged-in dashboard.
- **Prompt:** `/implement phase 4 and update prompts`. The user approved the three TDD behaviors and each test, and approved leaving out cross-card refresh on the dashboard for now.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **`tracking.services.set_status`:** sets `completed_at` when a title becomes Completed, keeps it if Completed is chosen again, clears it otherwise, and never changes the rating.
    2. **`set_rating`:** 1–10 or clear on Completed and Dropped; 400 on Planned and Watching; `completed_at` untouched.
    3. **Dashboard "Recently completed"** is ordered by `completed_at`, not `updated_at`, so re-rating an old title doesn't move it.
  - **Built:**
    - the `completed_at` field and migration `tracking 0002`;
    - the `set_status` view now uses the service;
    - rating validation (only "1"–"10" or empty, otherwise 400; only your own entries, otherwise 404);
    - the rating badge and 1–10 picker, a `<details>` grid with Clear. It sits inside the status-pill wrapper so one swap updates both, shows only for Completed and Dropped, and opens automatically when an unrated title is marked Completed;
    - the rating appears in search rows, My Titles rows and the dashboard;
    - **the dashboard (Version A):** a "Welcome back" greeting, Continue watching (6 newest by `updated_at`), the My titles card reusing the My Titles partials (tabs don't change the address bar when embedded, through `?embed=1`), Recently completed (6 newest by `completed_at`, with rating badges), and empty states.
  - **Tests:** 107 in total, all passing, including when run with networking cut off. Phase 4 adds:
    - rating validation, the badge response, other users' and untracked titles (404), POST only and login;
    - the picker opening (and not reopening when already rated);
    - the view recording `completed_at`;
    - the rating surviving Completed → Watching → Completed while hidden;
    - the Dropped badge, and ratings in My Titles rows;
    - the dashboard: landing page, the three cards, ordering and the limit of 6, only your own data, empty states, and embedded tabs and status changes not changing the address bar.

    Application code coverage is 100%.
  - **Live MVP check** with the real TMDB token, in headless Chrome driven by a throwaway DevTools script. A brand-new user:
    - signed up and landed on the dashboard;
    - marked *Arcane* and *Dune* Completed (the picker opened automatically each time) and rated them 10 and 9;
    - tracked *Shōgun* and *Frieren* as Watching and *Poor Things* as Planned (no rating control).

    The dashboard showed the correct cards. Re-rating *Arcane* to 8 didn't move it after a reload. *Dune* → Watching hid the rating, and → Completed brought back ★ 9. The test user and its titles were deleted afterwards.
- **Files created or modified:**
  - Created: `tracking/services.py`, `tracking/migrations/0002_watchentry_completed_at.py`, `tracking/tests/test_services.py`, `tracking/tests/test_rating.py`, `core/tests/test_dashboard.py`, `templates/core/dashboard.html`, `templates/core/partials/rating_badge.html`.
  - Modified: `tracking/models.py`, `tracking/views.py`, `tracking/urls.py`, `tracking/templatetags/tracking_tags.py`, `core/views.py`, `catalog/views.py`, `templates/core/partials/status_pill.html`, `templates/tracking/my_titles.html`, `templates/catalog/search.html`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions (approved by the user):**
  - **The rating badge lives inside the status-pill wrapper,** so a status change shows or hides it in the same swap.
  - **The dashboard's My titles tabs don't change the address bar** (`?embed=1`).
  - **Cross-card refresh is left out for now:** changing a status in one dashboard card doesn't refresh the other cards until a reload.
  - **The "Welcome back, {username}" heading is kept** on the dashboard. It also keeps the Phase 1 display test meaningful.
- **Problems encountered and solutions:**
  - **A Phase 1 regression:** the regression run caught that the old test expected the "Welcome back" placeholder. It was fixed by keeping the greeting on the dashboard rather than editing the old test.
  - **A stray template line:** an empty `{% for %}` loop was accidentally left in the rating badge template, and was removed before tests ran.
  - **Wrong test expectations:** two new tests expected `&amp;embed=1`, but Django doesn't escape literal template text, so the page has `&embed=1` (valid HTML). The expectations were corrected.
  - **Known limitation:** on My Titles' Watching tab, marking a title Completed removes the row (it changes tab), so the automatic rating prompt isn't visible there. It opens in search results and dashboard pills, and the title can be rated on the Completed tab.
- **Commit:** "Add ratings, completion dates, and MVP dashboard" (approved by the user)

## Session 16: 2026-12-10: Phase 5, title details and Browse

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments), which delegates to `tdd`.
- **Purpose:** Implement Phase 5 of `IMPLEMENTATION_PLAN.md`: the title detail page, outage fallbacks, the 30-day refresh and Browse with the Anime tab.
- **Prompt:** `/implement phase 5 and update PROMPTS.md`. The user approved the three TDD behaviors and each test.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **The detail page during an outage** shows stored basics plus a notice, or a friendly page for unknown titles, and never a 500.
    2. **Stored titles refresh after `MEDIA_REFRESH_DAYS` (30)**, and recent copies are untouched.
    3. **Browse tabs:** All = trending, Movies and TV = popular, Anime = `discover_anime` with a TV/Movies toggle that starts on TV.
  - **Built:**
    - `tmdb.trending`, `discover` and `discover_anime`, all cached;
    - `services.refresh_if_stale` and a shared `_stored_fields` helper;
    - the full detail page: genres, runtime or seasons, the status pill and rating;
    - Browse with tabs, the anime toggle, a poster grid with status pills, paging, `hx-push-url`, `Vary` and the outage message;
    - title links from search, My Titles and the dashboard;
    - the Browse sidebar link.
  - **Tests:** 135 in total, all passing, including when run with networking cut off. That includes the outage-rule test (the dashboard, My Titles and status changes work with every TMDB function failing). Application code coverage is 100%; `check` and `makemigrations --check` are clean.
  - **Paused:** the session hit the usage limit after the tests, and resumed once the limit reset.
  - **Live check** with the real token, in headless Chrome driven by a throwaway DevTools script:
    - clicking a search result opened *Shōgun*'s detail page (genres, overview, seasons), and changing its status there worked;
    - Browse tabs All, Movies, TV and Anime each showed their own list and updated the address bar;
    - the Anime → Movies toggle showed Japanese animated films, all 20 tagged Anime;
    - Back returned to Anime/TV.
  - **Outage check** (a temporary server on port 8001 with an invalid token):
    - the tracked title showed stored basics plus the notice;
    - an untracked title showed the friendly page;
    - Browse showed its message;
    - the dashboard and My Titles worked normally;
    - the log recorded `returned 401` for each TMDB call.
  - **Cleanup:** the temporary user and its titles were deleted afterwards.
- **Files created or modified:**
  - Created: `templates/catalog/detail.html`, `templates/catalog/browse.html`, `catalog/tests/test_detail.py`, `catalog/tests/test_browse.py`, `core/tests/test_outage_rule.py`.
  - Modified: `catalog/tmdb.py`, `catalog/views.py`, `catalog/urls.py`, `catalog/services.py`, `config/settings.py` (`MEDIA_REFRESH_DAYS`), `templates/base.html`, `templates/catalog/search.html`, `templates/tracking/my_titles.html`, `templates/core/dashboard.html`, `static/css/watchparty.css`, `catalog/tests/test_tmdb.py`, `catalog/tests/test_views.py`, `PROMPTS.md`.
- **Problems encountered and solutions:**
  - **Detail RED:** the first run raised instead of failing, so `raise_request_exception = False` was used to observe the 500.
  - **`timedelta` import:** a test used `timezone.timedelta`, and was changed to import `datetime.timedelta` directly.
  - **Wrong test expectations (repeated mistake):** two tests again expected `&amp;` in literal template URLs, and were corrected.
- **Commit:** "Add title detail page, outage fallbacks, and Browse with Anime tab" (approved by the user)

## Session 17: 2026-12-10: Phase 6, friend requests and friendships

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 6 of `IMPLEMENTATION_PLAN.md`: friend requests, friendships, the Friends page and the sidebar badge.
- **Prompt:** `/implement phase 6 and update PROMPTS.md`. The user approved the three TDD behaviors and each test.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **Database rules:** a request to yourself and a duplicate pair in either direction both raise `IntegrityError`. These are `CheckConstraint` and `UniqueConstraint(Least, Greatest)`, in the regenerated `friends 0001` migration, which hadn't been applied or committed.
    2. **Crossed requests:** sending to someone who already asked you accepts their request (still one row, now accepted), and the username is matched ignoring capitals.
    3. **Accept and decline:** only the recipient can act (404 for the sender and outsiders), and declining deletes the row so a new request can follow. The RED run also showed one knock-on error, caused by the missing check letting the sender delete the row; it went away with the fix.
  - **Built:**
    - `friends/selectors.py`: `friends_of`, `are_friends` and incoming/outgoing request lists;
    - `send`, with every message in the plan's table;
    - `accept` and `decline`;
    - `unfriend`: from either side, 404 if you aren't friends, an `hx-confirm` dialog and a message with the shared-lists note;
    - the Friends page: add by exact username (no user browsing), incoming requests, sent requests and your friends. Every action swaps the page content and updates the sidebar badge out-of-band;
    - the `core.context_processors.nav_counts` context processor for the badge on every page;
    - the Friends sidebar link and an admin page.
  - **Tests:** 161 in total, all passing, including when run with networking cut off. Phase 6 adds:
    - each send message, including that a partial username doesn't match;
    - accept, and that an accepted request can't be declined;
    - unfriend (either side, only that friendship, can't remove a pending request this way, re-requesting afterwards, the confirm text);
    - the page sections, the out-of-band badge and that no strangers are listed;
    - the badge on every page (and not for the sender);
    - POST-only writes and the login requirement;
    - the selectors.

    Application code coverage is 100%.
  - **Two-user browser check:** two headless Chrome instances driven by a throwaway DevTools script, logged in as MayaChen and SamOkafor.
    - Maya sent to `SAMOKAFOR`, and Sam's badge showed 1. Sam accepted, both lists showed each other, and the badge cleared.
    - Unfriend showed the confirm dialog with the note.
    - Crossed requests became an immediate friendship.
    - A misspelled name and Maya's own name each gave the right message.
    - The test users were deleted afterwards.
- **Files created or modified:**
  - Created: `friends/` (`apps.py`, `models.py`, `selectors.py`, `views.py`, `urls.py`, `admin.py`, `migrations/0001_initial.py`, `tests/test_models.py`, `tests/test_views.py`, `tests/test_selectors.py`), `templates/friends/index.html`, `core/context_processors.py`.
  - Modified: `config/settings.py` (the app and context processor), `config/urls.py`, `templates/base.html`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions:**
  - **Every Friends action returns the whole page content,** not just one section, plus the badge out-of-band, so all four sections always stay consistent (an accept moves a person from requests to friends). The plan said each form would swap only its own section; this is a small simplification.
  - **`forms.py` wasn't created.** The add-a-friend form is a single text field validated in the view, so a form class added nothing.
  - **Unfriending shows a browser confirmation through htmx's `hx-confirm`,** with no custom JavaScript.
- **Problems encountered and solutions:**
  - **A knock-on error** during behavior 3's RED, explained above.
- **Commit:** "Add friend requests, friendships, and Friends page" (approved by the user)

## Session 18: 2026-12-10: Phase 7, profiles, privacy and friends on the dashboard

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 7 of `IMPLEMENTATION_PLAN.md`: profile pages, the privacy setting, titles in common and the dashboard Friends card.
- **Prompt:** `/implement phase 7 and update PROMPTS.md`. The user approved the three TDD behaviors, the `context` integration detail, and each test.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **`core.permissions.can_see_activity`:** all six cases (yourself, a friend with Friends, a friend with Only me, a non-friend with either setting, a pending request only).
    2. **Each profile shows exactly what's allowed:** a visible friend shows titles and titles in common; an "Only me" friend shows the privacy notice and no titles; a stranger shows only the username and Send request.
    3. **`titles_in_common`** counts only titles **both** users completed. Behavior 2 temporarily counted any shared title, and this test caught and fixed it.
  - **Built:**
    - `/u/<username>/` profiles: looked up ignoring capitals, showing titles by status, ratings only where allowed, and titles in common;
    - a `relationship()` helper and a friend button for every state (Send request, Request pending, Accept/Decline, Unfriend);
    - the privacy form on your own profile (`accounts:privacy`: POST only, 404 for anyone else, 400 for an invalid value);
    - Phase 6's endpoints now answer `context=profile` and `context=dashboard` with the matching piece plus the out-of-band badge;
    - the dashboard Friends card (`core/dashboard.py` plus a partial): requests first, then friends with watching posters and the in-common count, or "Activity is private";
    - the Profile link in the account menu, and usernames on the Friends page linking to profiles.
  - **Tests:** 182 in total, all passing, including when run with networking cut off. Phase 7 adds:
    - profile lookup, 404, ratings only where allowed, your own profile (privacy form, no in-common section), login;
    - the friend button in each state, and send, accept and unfriend from a profile;
    - the privacy form (switch and back, not someone else's, invalid value, GET 405, hiding activity once switched);
    - the account-menu link;
    - the dashboard card (visible friend, private friend, requests first with working buttons, empty state).

    Application code coverage is 100%.
  - **Two-user browser check:** two headless Chrome instances, with seeded MayaChen and SamOkafor as friends and LeoMartins as a stranger.
    - The dashboard card showed Sam with "1 in common" and a *Shōgun* poster, and clicking opened his profile with his titles and *Arcane* in common.
    - Sam switched to Only me through his form: Maya's card showed "Activity is private" and his profile hid all titles.
    - Leo's profile showed only the name and Send request, and clicking changed it to "Request pending."
    - Sam switched back.
    - The test data was deleted afterwards.
- **Files created or modified:**
  - Created: `core/permissions.py`, `core/dashboard.py`, `core/tests/test_permissions.py`, `accounts/tests/test_profile.py`, `templates/accounts/profile.html`, `templates/core/partials/friends_card.html`.
  - Modified: `accounts/views.py`, `accounts/urls.py` (paths written in full; included at the root), `config/urls.py`, `friends/selectors.py`, `friends/views.py`, `friends/tests/test_selectors.py`, `core/views.py`, `core/tests/test_dashboard.py`, `templates/core/dashboard.html`, `templates/friends/index.html`, `templates/base.html`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions:**
  - **URLs:** the accounts URLs are now included at the root, with their paths written out in full (`accounts/login/`, `u/<username>/`), so profiles can live at `/u/…` under the same `accounts` namespace. The existing addresses are unchanged.
  - **The privacy form** is a plain form with a redirect (not htmx), because it changes what the whole page shows.
  - **`accounts/forms.py` wasn't changed:** the privacy choice is two radio buttons validated against `User.ActivityVisibility` in the view.
- **Problems encountered and solutions:**
  - **Repeated escaping slip:** behavior 2's test again expected an escaped apostrophe in literal template text; a mechanical fix was made with the user's approval.
  - **A browser-script bug:** the script's text-cleanup pattern lost its backslash, so the printed output dropped the letter "s." This was display only; the screenshots and tests confirm the page text.
- **Commit:** "Add profile pages, privacy setting, and dashboard friends card" (approved by the user)

## Session 19: 2026-12-10: Phase 8, personal watch lists

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 8 of `IMPLEMENTATION_PLAN.md`: watch lists, the "+ List" menu, removing items, and rename and delete.
- **Prompt:** `/implement phase 8 and update PROMPTS.md`. The user approved the three TDD behaviors and each test.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **Database rules:** list names are unique per owner ignoring capitals (another owner may reuse a name), and a title appears once per list. These are in the regenerated `lists 0001` migration, which hadn't been applied or committed.
    2. **Create:** creating a list also creates its owner membership in one transaction, and a duplicate name shows "You already have a list with that name" with no second list. The RED run failed first on the missing membership.
    3. **`add_item`:** the item is created with `added_by`, the reply is "Added to Horror Month (1 title)", and a second add says "Already on this list" with still one row. The pre-check is backed by catching `IntegrityError`.
  - **Built:**
    - **Models and permissions:** the `lists` app (`WatchList`, `ListMembership`, `ListItem`); `core/permissions.py` gains `visible_lists_for`, `editable_lists_for`, `can_view_list`, `can_edit_list` and `can_manage_list` (owner only for now).
    - **Pages:**
      - the index with item counts;
      - create and rename (one form);
      - the detail page (poster, title link, "added by" or "a deleted user", your status pill, remove ✕);
      - delete (`hx-confirm`, then `HttpResponseClientRedirect` to the index);
      - remove item (the row is replaced by nothing, and the count updates out-of-band).
    - **The "+ List" button:** a `<details>` menu that loads your lists on first open (`hx-trigger="toggle once"`), on search rows, Browse cards, the detail page, My Titles rows and dashboard Continue watching cards. A brand-new title when TMDB is down gives a friendly message; a bad title gives 400.
    - **Other:** the Lists sidebar link and admin pages.
  - **Tests:** 209 in total, all passing, including when run with networking cut off. Phase 8 adds:
    - the membership rule and the list label;
    - the index (only your own lists, with counts);
    - create redirect; detail contents; "a deleted user"; rename (unique, keeping the same name, changing it); delete (`HX-Redirect` and a normal redirect, with items removed);
    - remove with the out-of-band count;
    - other users' lists giving 404 on every action;
    - POST-only and login;
    - the sidebar link;
    - the menu (only your own lists, the no-lists message); fetching a new title; TMDB down; invalid input 400; the duplicate safety net;
    - the button on all five pages;
    - the three permission functions, and the 403 wiring (patched) for Phase 9.

    Application code coverage is 100%.
  - **Live check** with the real token, in headless Chrome driven by a throwaway DevTools script:
    - created "Horror Month"; "horror month" showed the error;
    - from the search dropdown, "+ List" added *Godzilla Minus One* (1 title) and a second title (2 titles), and adding *Godzilla* again said "Already on this list";
    - the list page showed both titles with "added by"; removing one updated the count to "1 title";
    - renamed it to "Spooky Season";
    - deleting it (with a confirmation) returned to an empty Lists page.

    The temporary user was deleted afterwards.
- **Files created or modified:**
  - Created: `lists/` (`apps.py`, `models.py`, `forms.py`, `views.py`, `urls.py`, `admin.py`, `migrations/0001_initial.py`, `tests/test_models.py`, `tests/test_views.py`), `templates/lists/index.html`, `form.html`, `detail.html`, `add_menu.html`, `templates/core/partials/add_to_list_button.html`.
  - Modified: `core/permissions.py`, `core/tests/test_permissions.py`, `config/settings.py`, `config/urls.py`, `templates/base.html`, `templates/catalog/search.html`, `templates/catalog/browse.html`, `templates/catalog/detail.html`, `templates/tracking/my_titles.html`, `templates/core/dashboard.html`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions:**
  - **Removing an item** swaps its row for an empty response plus the out-of-band count, rather than `hx-swap="delete"`, matching the My Titles approach from Phase 3.
  - **The "+ List" menu** loads lazily on first open, so pages with many titles don't fetch every menu.
  - **On the dashboard's Continue watching cards,** "+ List" replaced the small "N minutes ago" label to keep the cards compact.
- **Problems encountered and solutions:**
  - **Imports in the middle of a test file:** imports appended mid-file were moved to the top.
  - **Coverage gaps:** `can_view_list` (unused until Phase 9) and the 403 branches (unreachable while only owners can see lists) were covered with direct and patched tests.
  - **Two browser-script quirks:** a pattern lost its backslash, causing a "JS ERROR" in a print line only; and a "starts with Pearl" match picked *Pearl Jam: Imola 2022*. Neither affected the app.
- **Commit:** "Add personal watch lists with add-to-list menu" (approved by the user)

## Session 20: 2026-12-10: Phase 9, list collaboration, roles and visibility

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 9 of `IMPLEMENTATION_PLAN.md`: members and roles, visibility, leaving, notes, read-only viewers, the dashboard Collaborative lists card, and lists on profiles.
- **Prompt:** The user approved starting Phase 9 ("i approve"), then the three TDD behaviors and each test.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **The permission matrix:** `can_view_list`, `can_edit_list`, `can_manage_list` and `visible_lists_for`, for 3 visibilities × 5 viewer types (owner, editor, viewer, a friend who isn't a member, a stranger).
    2. **`add_member`:** a friend is added with a role; a non-friend (crafted request) gets 400; adding an existing member gives "X is already a member" and leaves the role unchanged.
    3. **Viewers are read-only:** the page shows "You're a viewer (read only)"; adding, removing and editing notes all return 403; nothing changes; and the list isn't in the viewer's "+ List" menu.
  - **Built:**
    - `core/permissions.py`: roles from `ListMembership`, visibility rules, and members keeping access after an unfriend;
    - all list writes follow "can't see → 404, can't edit → 403";
    - the owner-only members section (add a friend with a role, change role, remove), plus the `change_role` and `remove_member` endpoints. The owner can't be demoted or removed;
    - `leave` (non-owners; the owner gets 400; an htmx redirect to Lists) and `visibility` (owner only, a selector that saves on change);
    - notes (inline form for owners and editors that swaps the row; read-only text for viewers);
    - the Lists page split into My lists / Shared with me, with visibility and role tags;
    - the dashboard Collaborative lists card (`core/dashboard.py` and `lists_card.html`), whose `<details>` cards expand in place through `hx-get` of the list's preview fragment (htmx-aware `detail`, with `Vary`);
    - a lists section on profiles, filtered by `visible_lists_for`.
  - **Tests:** 228 in total, all passing, including when run with networking cut off. Phase 9 adds:
    - a view-level status-code matrix for 3 visibilities × 6 viewer types (including anonymous);
    - access kept after an unfriend;
    - member management (role change, remove, the owner protected, roles validated, only the owner manages, the section offers only non-member friends);
    - leave (editor yes, owner 400, non-htmx redirect, non-member 404);
    - visibility (owner, invalid value, editor 403);
    - notes (editor saves and gets the row back, 200-character cap, viewer read-only with "added by");
    - the index split;
    - the dashboard card and preview;
    - profile lists by viewer;
    - the duplicate-member safety net.

    Application code coverage is 100%.
  - **Multi-user browser check** (real TMDB token, five headless Chrome sessions driven by a throwaway DevTools script):
    - Maya added Priya as editor and Sam as viewer through the form;
    - Priya added *Chainsaw Man* from search and saved a note;
    - Sam saw read-only, with no edit controls and the list absent from his "+ List" menu;
    - Maya switched to Friends: Leo (friend, not a member) could open it and Hana (stranger) got 404;
    - Priya left, and her Shared with me section emptied;
    - Maya's dashboard card expanded to show the item.

    The test data was deleted afterwards.
- **Files created or modified:**
  - Created: `lists/tests/test_permissions.py`, `lists/tests/test_members.py`, `templates/core/partials/lists_card.html`.
  - Modified: `core/permissions.py`, `core/dashboard.py`, `core/views.py`, `lists/views.py`, `lists/urls.py`, `templates/lists/detail.html`, `templates/lists/index.html`, `templates/accounts/profile.html`, `templates/core/dashboard.html`, `accounts/views.py`, `catalog/tests/test_detail.py`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions:**
  - **The members section is shown only to the owner,** as planned. Other members see the owner's name and their own read-only status.
  - **The visibility selector saves when changed** (htmx `hx-trigger="change"`).
  - **The dashboard card's preview reuses the list's own URL:** an htmx request gets the compact preview, a normal request the full page.
  - **`lists/forms.py` wasn't changed:** member roles and visibility are single selects validated in the views.
- **Problems encountered and solutions:**
  - **Stray network request:** the test output showed a stray real-TMDB request, `TMDB /configuration failed: LocalProtocolError`. Its source was the Phase 5 `StoredTitleRefreshTests`, which hadn't patched `get_configuration`. A one-line setup patch was added; the assertions were unchanged, and the only remaining log lines are from deliberately mocked failures.
  - **Out-of-scope shortcut:** I wrote a forward-looking `hasattr(WatchList, "group")` check for Phase 10 into the index; it was removed.
  - **Unsupported template syntax:** escaped quotes inside a `{% with %}` string were replaced with plain wording.
  - **Repeated escaping slip:** the viewer-note test first expected an escaped apostrophe in literal template text, and was fixed before approval.
  - **Coverage gap:** the `add_member` duplicate safety net was uncovered, and was covered with a patched pre-check test.
  - **Note:** with `DEBUG` on, the 404 page is Django's detailed development page.
- **Commit:** "Add list collaboration, roles, visibility, and notes" (approved by the user)

## Session 21: 2026-12-10: Phase 10, create watch groups and invite friends

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 10 of `IMPLEMENTATION_PLAN.md`: watch groups with a single admin and a shared list, friend invites with the sharing notice, the 20-member limit and the Groups badge.
- **Prompt:** `/implement phase 10 and update PROMPTS.md`. The user approved the three TDD behaviors and each test.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **Database rules:** `one_admin_per_group` (partial unique), `unique_group_member`, `unique_group_name_per_creator_ci` (lowercased name) and `one_pending_invite` (partial unique; declined invites don't block). These are in the regenerated `groups 0001` migration, which hadn't been applied or committed.
    2. **Create:** one transaction makes the group, the admin membership and a private shared `WatchList` linked through the new `WatchList.group` (migration `lists 0002`). A duplicate name shows "You already have a group with that name." The shared list stays off the Lists page because it has no list membership rows.
    3. **The 20-member limit** (`settings.GROUP_MAX_MEMBERS`): invite counts members plus pending invites; accept re-checks members only. Both answer "This group is full (20 members)."
  - **Built:**
    - **Invites:** `invite` (admin only: 403 for members, 404 for outsiders; friends only, others get 400; already-member and already-pending messages; a database safety net), `accept_invite` and `decline_invite` (only the invitee, others get 404; decline keeps the row as declined).
    - **The Groups page:** pending invites with "Invite from…", the sharing notice, and Join and Decline; then compact group cards with role tag, member avatars (admin first) and, for admins, an invite box offering only friends who aren't members or already invited. Actions swap the page content and update the sidebar badge out-of-band.
    - **Sidebar and admin:** the `group_invite_count` in `nav_counts`, the Groups sidebar link and badge, and admin pages.
    - **List permissions:**
      - group members count as editors of the shared list;
      - `visible_lists_for` includes it for group members;
      - `editable_lists_for` leaves group lists out of the "+ List" menu for now (Phase 11 adds them);
      - `can_manage_list` is False for a shared list, so it can't be renamed, deleted or shared apart from its group.

      Profiles exclude group lists.
  - **Tests:** 245 in total, all passing, including when run with networking cut off. Phase 10 adds:
    - invite (notice and badge, permissions, non-friend 400, duplicate messages, invite box options, accept and decline, only the invitee, the duplicate safety net);
    - pages (create form, empty state, POST-only, login, sidebar link, label);
    - shared-list access (members view and edit, outsiders don't, nobody manages it directly; kept out of Lists, the menu, profiles and the dashboard; no rename or delete, and a direct delete gets 403).

    Application code coverage is 100%.
  - **Two-user browser check:** headless Chrome, with seeded friends MayaChen and SamOkafor and the stranger HanaSato.
    - Maya created "Friday Movie Club" through the form; it was on Groups and not on Lists.
    - The invite box offered only Sam. Sam's badge showed 1, and his invite showed the sharing notice. He joined, and the badge cleared.
    - Hana was never offered, and a crafted POST inviting her got 400.
    - The test data was deleted afterwards.
- **Files created or modified:**
  - Created: `groups/` (`apps.py`, `models.py`, `forms.py`, `views.py`, `urls.py`, `admin.py`, `migrations/0001_initial.py`, `tests/test_models.py`, `tests/test_views.py`), `lists/migrations/0002_watchlist_group.py`, `templates/groups/index.html`, `templates/groups/form.html`.
  - Modified: `lists/models.py`, `core/permissions.py`, `core/context_processors.py`, `accounts/views.py` (profiles exclude group lists), `config/settings.py` (the app and `GROUP_MAX_MEMBERS`), `config/urls.py`, `templates/base.html`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions:**
  - **Members reach the shared list through their group membership,** not list membership rows, so the shared list never appears on Lists pages or cards.
  - **A shared list can't be managed on its own** (`can_manage_list` is False). Deleting it separately would leave a group without its list.
  - **Inviting happens from the Groups page cards for now.** The full group page is Phase 11.
  - **`lists/views.py` needed no change:** the Lists page is built from list memberships, which shared lists don't have.
- **Problems encountered and solutions:**
  - **Behavior 2's first run errored** (`.get()` raised `DoesNotExist`). The lookups were changed to return `None`, with the same checks.
  - **An overcomplicated test** (patching a related manager with `create=True` and an `__import__` trick) was replaced with a simple patch of `GroupInvite.objects.create`.
  - **Avatar order:** the avatars listed the admin last (`-role` sorts descending), fixed to `role`. My first `sed` edit for this put a comment before the closing parenthesis and broke the file. That was caught immediately (the tests didn't run), fixed, compiled, and the full suite rerun.
- **Commit:** "Add watch groups, shared lists, and friend invites" (approved by the user)

## Session 22: 2026-12-10: Phase 11, group page, member grid and membership management

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 11 of `IMPLEMENTATION_PLAN.md`: the group page, shared-list editing, the member-by-title grid with the privacy exception, leave, remove and delete, and the dashboard Watch groups card.
- **Prompt:** `/implement phase 11 and update PROMPTS.md`. The user approved the three TDD behaviors and each test.
- **Work completed:**
  - **TDD.** Each behavior went red → green with the user's approval:
    1. **The member grid** (`groups/grid.py`): you first, then members; one row per shared-list title in the order added; cells from each member's own `WatchEntry`. The RED run showed the scaffolding hiding an "Only me" member. The fix is a dedicated, documented exception helper, `group_member_statuses(group, items)`, which reads statuses **only** for the shared list's titles (a title outside the list never appears).
    2. **Leave and remove:** members can leave; the admin's leave gets 400; only the admin removes members (others get 403); the admin can't remove themselves (400).
    3. **Delete:** members get 403; the admin's delete removes the group, its shared list and that list's items (through `WatchList.group` CASCADE), its memberships and its invites, and returns `HX-Redirect` to Groups. Stored `MediaItem`s stay.
  - **Built:**
    - **The group page** `/groups/<id>/` (members only, everyone else 404): description, the "Who has watched what" grid (colored dots, legend, scrolls sideways), the shared list (reusing the list row partial with notes, status and remove), the member list with the admin's Remove buttons, and **Leave group** or **Delete group** with confirmations.
    - **`/groups/<id>/grid/`**, the fragment the dashboard expands to.
    - **The "+ List" menu** now offers your groups' shared lists, marked "◉ … group".
    - **The dashboard Watch groups card** (`core/dashboard.py`, `groups_card.html`): invites with Join and Decline working in place (`context=dashboard`, plus the out-of-band badge), compact cards with role, avatars and the headline "Now: X — n of m watching" (or "N titles on the shared list"), expanding to the grid.
    - **Group names on the Groups page** link to the group page.
  - **Tests:** 262 in total, all passing, including when run with networking cut off. Phase 11 adds:
    - outsiders get 404 on the page, the grid, every action and the shared list;
    - page contents; admin versus member controls;
    - any member adding and removing shared titles;
    - the grid fragment showing an "Only me" member's shared-title status while her profile stays private;
    - the grid reflecting a member's own status change;
    - the remove response;
    - leave and delete redirects with and without htmx; POST only;
    - the name links;
    - the dashboard card (headline with and without watching, invites, expand link, joining from the dashboard).

    Application code coverage is 100%.
  - **Three-user browser check** (real TMDB token, headless Chrome driven by a throwaway DevTools script; seeded MayaChen as admin with SamOkafor and PriyaPatel):
    - Maya added three titles from search through the group list in "+ List" (1 → 2 → 3).
    - Sam set *The Wild Robot* to Watching, which showed in Maya's grid (columns: You, PriyaPatel, SamOkafor).
    - Priya completed *Dune* and switched to Only me: her dot still showed in the grid, while her profile said private and the dashboard Friends card said "Activity is private."
    - Sam left (confirmation shown), and Maya had only "Delete group."
    - The dashboard card expanded to the grid.
    - Maya deleted the group, was redirected to Groups, and the database had 0 groups, 0 shared lists and 0 list items.
    - The test data was deleted afterwards.
- **Files created or modified:**
  - Created: `groups/grid.py`, `groups/tests/test_grid.py`, `groups/tests/test_membership.py`, `groups/tests/test_detail.py`, `templates/groups/detail.html` (with the grid and members partials), `templates/core/partials/groups_card.html`.
  - Modified: `groups/views.py`, `groups/urls.py`, `groups/tests/test_views.py`, `core/permissions.py` (`editable_lists_for` includes group lists), `core/dashboard.py`, `core/views.py`, `templates/lists/add_menu.html`, `templates/groups/index.html`, `templates/core/dashboard.html`, `static/css/watchparty.css`, `PROMPTS.md`.
- **Important decisions:**
  - **The grid partial lives inside `groups/detail.html`** (`#grid`), instead of the plan's separate `groups/partials/grid.html`, following the project's partials-in-the-page convention.
  - **The privacy exception is one named helper** with a docstring pointing at the PRD rule. Profiles, friend cards and titles in common still use only `can_see_activity`.
  - **The shared list on the group page reuses the list page's row partial** and the existing `lists:add_item` and `lists:remove_item` endpoints, since group members pass `can_edit_list`.
- **Problems encountered and solutions:**
  - **A superseded Phase 10 test:** its assertion said the shared list was *not* in the "+ List" menu, which Phase 10 described as temporary. It was updated to the Phase 11 rule (shown, marked as a group list), and its dashboard check was narrowed to the Lists card, since the new Groups card rightly shows the group's name.
- **Commit:** "Add group page, member grid, and membership management" (approved by the user)

## Session 23: 2026-12-10: Phase 12, finishing, user-deletion rules and full verification

- **Claude skills used:** `/implement` (with the `CLAUDE.md` adjustments: Django's test runner, no ruff, no push), which delegates to `tdd`.
- **Purpose:** Implement Phase 12 of `IMPLEMENTATION_PLAN.md`: the official TMDB logo, the user-deletion rules, the coverage review, cleanup and a walkthrough of all 77 PRD stories.
- **Prompt:** `/implement phase 12 and update PROMPTS.md`. The user agreed this phase has no TDD behaviors (it's verification, and the deletion rules already exist in the models), and downloaded the official logo by hand because TMDB's site refuses automated downloads.
- **Work completed:**
  - **The user-deletion integration test** (`core/tests/test_user_deletion.py`). It deletes a user who has:
    - tracked titles;
    - friendships in both directions and a pending request;
    - an owned list with a member;
    - editor rights on another list, where they added an item with a note;
    - an administered group with a member, a shared-list item and a pending invite;
    - membership of a second group and an invite received to a third.

    Their entries, friendships, memberships, invites, owned list and administered group (with its shared list) all go. Other people's data and the stored titles stay. The item they added elsewhere keeps its note, gets a null `added_by`, and the list page shows "added by a deleted user". **The test passed at once**, as expected. To prove it can fail, `ListItem.added_by` was temporarily switched from `SET_NULL` to `CASCADE`: the test failed, and the file was restored (`makemigrations --check` clean).
  - **The official TMDB logo** (`static/img/tmdb-logo.svg`, downloaded by the user and checked for scripts, event handlers and outside links: none). It replaces the placeholder in the footer (20px tall, against the brand's 47px) and on the About page. The layout test now checks for the logo and that the placeholder is gone.
  - **Cleanup:**
    - removed the leftover dimmed-navigation CSS (`nav-soon`), since all six links are live;
    - found no `print`, `breakpoint` or `pdb` in application code;
    - found no unused templates. `registration/login.html` looked unused to a text search, but it's Django's `LoginView` default and is used.
  - **`DEBUG` check:** ran the app with `DJANGO_DEBUG=0`. Pages and 404s work without tracebacks. Static files aren't served with `DEBUG` off, which is Django's normal behavior and only matters for a real deployment (it would need `collectstatic` plus a web server or a static-files package). Nothing was changed for this.
  - **Coverage:** 263 tests pass offline. Permissions, the TMDB client, both `services.py` modules and every view are at 100% line and branch coverage, so no gap-filling tests were needed.
  - **Walkthrough of stories 1–77** (real TMDB token, headless Chrome driven by a throwaway DevTools script). The script used real sign-ups, the admin site and in-page requests carrying the session and CSRF token. Accounts: MayaChen, SamOkafor, PriyaPatel, a stranger HanaSato and a temporary admin. **Every story passed:** 115 checks, plus a second copy of the app running with an invalid token for stories 23–25.
    - Highlights: the admin reset Priya's password (her old session was signed out), and the admin deleted Sam, leaving his list item as "added by a deleted user."
    - Failures during the run were all mistakes in the script, and each was fixed and rerun: a stale session after the password reset, apostrophes escaped in raw HTML, a guessed "+ List" menu URL (which had made one check pass without proving anything), a note inside an edit box, and a pattern for the open rating picker.
    - All test data (18 users, 5 titles, 48 sessions) was deleted afterwards.
- **Files created or modified:**
  - Created: `core/tests/test_user_deletion.py`, `static/img/tmdb-logo.svg`.
  - Modified: `templates/base.html`, `templates/core/about.html`, `static/css/watchparty.css`, `core/tests/test_views.py`, `PROMPTS.md`.
- **Important decisions:**
  - **No TDD behaviors this phase** (agreed with the user). Proving the deletion test can fail stands in for the RED step.
  - **No change for serving static files without `DEBUG`.** That would need a new package (ask first) and is out of scope for a local student project.
- **Problems encountered and solutions:** none in the app. The walkthrough found no bugs, so no fixes or fix tests were needed.
- **Commit:** "Add TMDB attribution, user deletion tests, and final verification" (approved by the user)

## Session 24: 2026-12-10: Automated testing review

- **Claude skills used:** none (a direct request).
- **Purpose:** A complete automated testing review:
  - run the suite, the Django system checks and the migration checks;
  - check formatting and lint;
  - look for missing tests in authentication, permissions, search, watched lists, friendships, shared history, collaborative lists, watch groups, API errors, form validation and duplicate prevention;
  - fix what's appropriate, without hiding, skipping or deleting tests.
- **Prompt:** "perform a complete automated testing review… Update PROMPTS.md."
- **Work completed:**
  - **Suite:** 263 tests passed offline (`HTTPS_PROXY` pointed at a dead port, no `TMDB_TOKEN`), with none failing, skipped or erroring.
  - **Checks:** `check` was clean. `makemigrations --check` reported no changes, there were no unapplied migrations, and `migrate --plan` was empty. `check --deploy` gave only the usual local-development warnings (W004, W008, W009, W012, W016).
  - **Lint and formatting:** ruff, flake8, black and the like aren't installed, and the project rules require asking before adding packages. The review used `compileall` with warnings as errors, `tabnanny`, and a throwaway standard-library checker in the scratchpad (unused imports, duplicate definitions that hide tests, f-strings, bare `except`, `== None`, unused variables, tests without assertions, line length, whitespace).
  - **Missing-test review:** every listed area already had tests for its behavior, permissions and failure paths. The gap was unusual input sent straight to endpoints, plus a few form-validation edges. `core/tests/test_untrusted_input.py` adds 8 tests:
    - non-numeric member IDs;
    - impossibly large title IDs in every title URL;
    - bad title IDs sent to add-to-list;
    - blank or over-long list names;
    - blank group names and over-long descriptions;
    - a blank friend username;
    - the 200-character note limit;
    - clearing a rating.
- **Problems discovered and fixed** (the three bugs failed their new tests first, then passed):
  1. **A non-numeric member ID** ("abc", empty, "1.5") sent to the group invite or list add-member endpoint caused a **server error (500)**. Now it returns 400 with the existing "You can only invite/add your friends" message (`groups/views.py`, `lists/views.py`, using `isdecimal()` before the lookup).
  2. **A 25-digit title ID** in a title URL caused a **500** when setting a status (SQLite can't store it), and on the detail page and "+ List" menu it made a pointless TMDB call. All title URLs now take at most 10 digits (`TMDB_ID_PATTERN` in `catalog/tmdb.py`, used by the catalog, tracking and lists URLs), so such URLs are 404.
  3. **Add-to-list** accepted "²" (which `str.isdigit()` allows but `int()` rejects) and 25-digit IDs, giving a **500**. It now checks against the same pattern and returns 400 "Invalid title."
  4. **Lint:** removed an unused `HttpResponse` import (`lists/views.py`), and added a missing assertion to `test_same_tmdb_id_for_movie_and_tv_is_allowed` (it previously passed just by not raising).
- **Results after the fixes:** 271 tests pass offline. `check` and `makemigrations --check` are clean. Application code is still at 100% line and branch coverage, and has no lines over 119 characters.
- **Remaining issues (not changed):**
  - **70 test-file lines are over 119 characters.** Reformatting them is a formatting sweep, which `CLAUDE.md` asks to avoid.
  - **No real linter or formatter in the project.** Adding ruff needs the user's approval.
  - **Expected TMDB warnings print during four client tests.** This is harmless log output.
  - **The `check --deploy` warnings** only matter for a real deployment.
  - **One false positive** from the throwaway checker (the `02d` in `f"friend{i:02d}"`).
- **Files created or modified:**
  - Created: `core/tests/test_untrusted_input.py`.
  - Modified: `catalog/tmdb.py`, `catalog/urls.py`, `tracking/urls.py`, `lists/urls.py`, `lists/views.py`, `groups/views.py`, `tracking/tests/test_models.py`, `PROMPTS.md`.
- **Commit:** "Fix crashes on malformed IDs found in testing review" (approved by the user)

## Session 25: 2026-12-10: README

- **Claude skills used:** none (a direct request).
- **Purpose:** Review the whole project and write `README.md`, with every command matching the real configuration and no invented commands, credentials or settings.
- **Prompt:** "Review the entire project and create README.md…", listing the sections to include.
- **Work completed:**
  - Wrote `README.md` covering:
    - the description, features and stack;
    - prerequisites;
    - installation (virtual environment, dependencies, environment variables, migrations, admin account, the server);
    - tests and coverage;
    - formatting and lint checks;
    - sample data and accounts;
    - limitations;
    - an index of the project documents.
  - **Facts checked against the project:**
    - **Settings:** `TMDB_TOKEN`, `DJANGO_SECRET_KEY` and `DJANGO_DEBUG`; `ALLOWED_HOSTS`; SQLite; cache times in `catalog/tmdb.py`; the 30-day refresh.
    - **Dependencies:** the pinned versions in `requirements.txt`, and Python 3.14.7 in `.venv`.
    - **Account setup:** `createsuperuser` asks for an optional email (`REQUIRED_FIELDS`). The password validators. The Browse tab names.
    - **Data loading:** the project has no fixtures or seed commands, so the README says so and explains how to create sample accounts through sign-up. No passwords are given.
    - **`.env`:** the app doesn't read `.env` files (no python-dotenv), so the README says to set real environment variables.
  - **Ran in PowerShell with the virtual environment active** (all succeeded):
    - `compileall`;
    - `tabnanny`;
    - `check`;
    - `makemigrations --check --dry-run`;
    - `showmigrations` (0 unapplied);
    - a single-module test run;
    - `help createsuperuser`;
    - a check that `coverage` is on the PATH.
- **Corrected during the review:** the Browse tabs are All, Movies, TV and Anime (the first draft said "Trending").
- **Files created or modified:** Created `README.md`. Modified `PROMPTS.md`.
- **Commit:** "Add README with setup, testing and limitations" (approved by the user)
