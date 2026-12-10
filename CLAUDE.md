# CLAUDE.md: Watchparty

Instructions for working in this repository. The details live in four documents. Read them; don't restate them:

| Document | What it's for |
|---|---|
| `prd/entertainment-tracker.md` | **What** to build: user stories, rules, scope |
| `RESEARCH.md` | **Why** each technical choice was made, with sources and verified facts |
| `IMPLEMENTATION_PLAN.md` | **How and in what order**: 13 phases with tasks, files, tests, browser checks, acceptance criteria |
| `PROTOTYPE.md` + `prototypes/dashboard.html` | **How it looks**: Version A, "Control Room" |

If these documents disagree, the order of precedence is: the user's latest instruction, then `IMPLEMENTATION_PLAN.md`, then the PRD, then `RESEARCH.md`. Point out the conflict instead of guessing.

## Development rules (always follow these)

1. **Read the relevant implementation plan before coding.** That means the current phase in `IMPLEMENTATION_PLAN.md` plus its "Architectural decisions" section.
2. **Work only on the current approved phase.** If the user hasn't said which phase is approved, ask.
3. **Use TDD** (see "Testing requirements").
4. **Never skip automated tests.** Every acceptance criterion has a test, unless it's purely visual.
5. **Verify completed work in the browser** using the phase's "Browser verification" steps, and tell the user exactly what to check.
6. **Don't start the next phase without the user's approval.**
7. **Update `PROMPTS.md` after every AI session** (see "Git workflow").
8. **Never commit API keys, passwords or secrets.**
9. **Make no unrelated changes outside the current phase.** No drive-by refactors, renames, formatting sweeps or "while I'm here" fixes. Note them for the user instead.

---

## 1. Project overview

Watchparty is a Django web app for tracking movies, TV shows and anime (data from TMDB), with friends, collaborative lists and small watch groups. It's a **non-commercial student project**, and the interface is **desktop only**. The full requirements are in the PRD.

## 2. Application goals

The app delivers five workflows (phase mapping in `IMPLEMENTATION_PLAN.md`):

1. User accounts
2. Watched lists
3. Friends
4. Collaborative lists
5. Watch groups

Priority is a **working MVP first**: Phases 0–4 (sign up, search, track and rate titles, dashboard). After that, every phase must leave the app runnable.

## 3. Technology stack

- **Language and framework:** Python 3.14, Django `>=6.1,<6.2`, SQLite.
- **Frontend:** Django templates and htmx 2 (via `django-htmx`'s `{% htmx_script %}`; don't opt into htmx 4).
- **Third-party packages:** only `django-htmx`, `httpx` and `coverage`, pinned in `requirements.txt`. **Ask before adding any other package.**
  - This includes pytest, ruff, python-dotenv, DRF, factory_boy, django-guardian, django-rules, and any JavaScript or CSS framework.
- **Virtual environment:** the project uses its own at `.venv/` (`.venv\Scripts\Activate.ps1`). Don't use the virtual environment in `..\django-test\`.
- **Shell:** the user's shell is Windows PowerShell; give commands in PowerShell syntax.

## 4. Project architecture

- **One Django project** (`config/`) with focused apps. Views are server-rendered.
- **Interactivity comes from htmx** swapping template partials; there's no SPA and no JSON API.
- **TMDB access:** all of it goes through one module (`catalog/tmdb.py`).
- **Pages work from local data:** every page except search, browse and title detail reads only local tables, so the app keeps working when TMDB is down.
- **Permission and privacy rules** are plain functions in `core/permissions.py`.
- **Business rules** that more than one view uses go in a small `services.py` in the owning app, for example `tracking/services.py` (status changes) and `catalog/services.py` (get or create `MediaItem`). Views stay thin.

## 5. Django app organization

| App | Owns |
|---|---|
| `config/` | settings, root URLs |
| `core` | `base.html` shell, home (landing page and dashboard), about, `permissions.py`, `nav_counts` context processor, shared partials (status pill, type tag, rating badge, "+ List" button, poster) |
| `accounts` | custom `User` and manager, sign-up and login, profiles, privacy setting |
| `catalog` | `MediaItem`, TMDB client, search, browse, title detail, `tmdb_image` filter |
| `tracking` | `WatchEntry`, status and rating endpoints, My Titles |
| `friends` | `FriendRequest`, Friends page, `friends_of()` / `are_friends()` |
| `lists` | `WatchList`, `ListMembership`, `ListItem`, list pages, "+ List" menu |
| `groups` | `WatchGroup`, `GroupMembership`, `GroupInvite`, group page, member grid |

- **Templates:** `templates/<app>/…`, with shared partials in `templates/core/partials/`.
- **Static files:** `static/css/watchparty.css` (ported from prototype Version A) and `static/img/`.
- **Tests:** in `<app>/tests/` (`test_models.py`, `test_views.py`, …).
- **URLs:** every URL is **namespaced** (`app_name`) and uses the paths and names in the plan's URL table. Lists and groups use integer keys; profiles use `/u/<username>/`.

## 6. Database conventions

- **`AUTH_USER_MODEL = "accounts.User"`** has existed since the first migration. Always refer to it as `settings.AUTH_USER_MODEL` or `get_user_model()`, never `django.contrib.auth.models.User`.
- **Model shapes:** fields, relationships and constraints follow the plan's "Models and relationships" section exactly. Ask before adding or changing a field.
- **Integrity rules go in the database** (`Meta.constraints`), not only in forms:
  - Use `CheckConstraint(condition=...)`. **The `check=` argument was removed in Django 6.0.**
  - Use `UniqueConstraint(Lower("field"))` for uniqueness that ignores capitals.
  - Use `Least`/`Greatest` for friend pairs.
  - Use partial `UniqueConstraint(condition=Q(...))` for one admin per group and one pending invite.
- **Forms and views** must also check these rules and show the PRD's friendly messages. Treat `IntegrityError` as a safety net, not the user experience.
- **Choices:** use `TextChoices` for status, role and visibility fields.
- **Deletion:** foreign keys to `User` use `CASCADE`, except `ListItem.added_by` (`SET_NULL`, nullable). A group's shared list links from the list side (`WatchList.group`, `CASCADE`).
- **Migrations:**
  - Run `makemigrations` per app, and commit migrations with the phase that needs them.
  - **Never edit a migration that has already been committed.** Add a new one.
  - Never delete `db.sqlite3` to "fix" migrations without asking.
- **Transactions:** create related rows together with `transaction.atomic()`, for example a list plus its owner membership, or a group plus its admin membership and shared list.
- **Queries:** avoid N+1 queries on list pages; use `select_related` / `prefetch_related` where a template loops over related objects.

## 7. Coding standards

- Follow **PEP 8** and Django's coding style: 4-space indents, `snake_case` functions, `PascalCase` models, and imports grouped standard library / Django / local.
- Prefer clear, beginner-readable code over clever code: small functions, descriptive names, and no unnecessary abstraction or base classes.
- **Views:** function-based views are fine and preferred for htmx endpoints; class-based views are used where Django provides them (login, logout).
- **No hard-coded URLs:** use `{% url %}` and `reverse()`.
- **Comments** explain *why*, not *what*. Add a docstring when a function enforces a PRD rule, and name the rule (for example "Ratings are kept through status changes").
- **User-facing text** matches the wording in the PRD, such as "That username is taken" and "This group is full (20 members)."
- **Styling:** CSS goes only in `static/css/watchparty.css`, using the prototype's variables and status colors. No inline styles except one-off layout tweaks. No custom JavaScript; use htmx attributes and `<details>` menus.

## 8. Security requirements

- **Secrets come only from environment variables.**
  - `TMDB_TOKEN` (`os.environ.get`) and, when used, the Django `SECRET_KEY`.
  - Never put a token, key or password in code, templates, tests, fixtures, commit messages, `PROMPTS.md` or any other file.
  - Tests use fake values.
- **Keep the TMDB token on the server.** It must never reach templates or the browser.
- **Before every commit**, check that the staged changes contain no secrets.
  - `.env`, `db.sqlite3`, `.venv/` and `.claude/settings.local.json` are excluded by `.gitignore`. Don't override that.
- **Every change uses POST with CSRF protection.**
  - `CsrfViewMiddleware` stays on.
  - htmx sends the token through `hx-headers` on `<body>`.
  - Never use `@csrf_exempt`.
- **Escaping:** never mark TMDB or user text `|safe`; rely on Django's auto-escaping.
- **Treat browser input as untrusted.** Title data is fetched from TMDB on the server and never taken from form fields. Validate `media_type` (`movie`/`tv`), status, rating and role values.
- **Don't reveal what exists.** Objects a user can't see return 404, and there's no user browsing or partial username search.

## 9. Authentication and authorization requirements

- **Login required by default** through `LoginRequiredMiddleware`. Only home, about, sign-up and login use `@login_not_required`.
- **Accounts:**
  - Sign-up asks for a username and password only; there's no email and no email-based password reset.
  - Usernames are unique ignoring capitals, login ignores capitals, and display keeps the user's capitals.
  - Logout is POST-only.
- **All object-level and privacy checks** go through `core/permissions.py`: `can_see_activity`, `can_view_list` / `can_edit_list` / `can_manage_list`, and the group helpers. Never write ad-hoc permission logic in templates or views.
- **Failures:**
  - Filter querysets so hidden objects return **404**.
  - Return **403** for a forbidden write on something the user can see.
  - Return **400** for invalid input or a broken rule, such as the admin leaving or a non-friend member.
- **Key rules to keep in mind:**
  - The privacy setting is Friends or Only me.
  - The group grid is an **exception** to privacy, limited to shared-list titles only.
  - Friends-only adding and inviting is checked when it happens.
  - List owners can't leave; group admins can't leave and can only delete the group.
  - Groups have at most 20 members, counting pending invites.

  Full rules are in the PRD under "Authorization and privacy rules."

## 10. API integration conventions (TMDB)

- **Only `catalog/tmdb.py` calls TMDB.**
  - It uses API v3 through an `httpx.Client` with a `Bearer {settings.TMDB_TOKEN}` header and `timeout=10`.
  - Never call TMDB from templates, other apps or JavaScript.
- **Failures:** timeouts, connection errors, HTTP 429 and 5xx all raise **`TMDBUnavailable`**.
  - Views catch it and show the PRD's friendly fallback.
  - **No automatic retries.**
  - A failed 30-day `MediaItem` refresh is skipped silently.
- **Caching:** cache with Django's cache (`cache.get_or_set`): search about 10 minutes, details about 24 hours, configuration about 7 days.
- **Requests:**
  - Search uses `include_adult=false` and `language=en-US`, and drops `person` results.
  - The anime rule is genre 16 plus origin country JP or original language `ja`, written in one helper.
- **Images:** build image URLs only with the `tmdb_image` filter (configuration `secure_base_url` plus size plus path).
- **Local copies:** store only the small `MediaItem` subset, created through `get_or_create_media_item`, and refresh it after 30 days (TMDB forbids keeping data more than 6 months).
- **Attribution:** keep the official TMDB logo and the exact notice from the PRD in the footer and on the About page.

## 11. HTMX implementation conventions

- **One view serves both the fragment and the full page.**
  - When `request.htmx` is true, render a Django 6 partial (`render(request, "app/page.html#partial", ctx)`, defined with `{% partialdef %}`).
  - Otherwise render the full page.
  - Add `@vary_on_headers("HX-Request")` to such views.
- **Reads use `hx-get` and writes use `hx-post`**; never write with GET.
- **Address bar:** use `hx-push-url="true"` only when that URL renders a full page (tabs, browse, paging).
  - **The search dropdown must not push the URL.** Pressing Enter submits the form normally to `/search/`.
- **Live search:** `hx-trigger="input changed delay:500ms"`, with an `hx-indicator` spinner.
- **Row updates:** swap the row with `hx-target` plus `hx-swap="outerHTML"`, or use `hx-swap="delete"` for removals. Update counts and badges with `hx-swap-oob`.
- **Leaving the page:** after a delete that leaves the page, return django-htmx's `HttpResponseClientRedirect`.
- **Menus** (status, rating, "+ List") are `<details>` elements containing `hx-post` buttons. **No custom JavaScript.**
- **Errors:** fragment endpoints return friendly HTML, never a raw stack trace or JSON.

## 12. Testing requirements

- **Tools:**
  - **Runner:** Django's test runner, with `python manage.py test` (no pytest).
  - **Test classes:** `TestCase`, with shared data in `setUpTestData`, created using `User.objects.create_user()` and `Model.objects.create()`.
  - **Coverage:** `coverage run --branch --source=. manage.py test`, then `coverage report -m`.
- **TDD workflow:**
  - For each phase, use the **`tdd` skill** to pick up to three key behaviors and build them test-first (red → green, with approval stops).
  - **Every other requirement** in the phase still gets automated tests, written alongside the code, as listed in the plan's "Automated tests" for that phase.
- **Never call the real TMDB in tests.** Patch where the function is *looked up* (for example `@patch("catalog.views.tmdb.search")`), and test the client itself by patching `httpx.Client.get`. The full suite must pass offline.
- **What every phase must test (where it applies):**
  - htmx views, both without the `HX-Request` header (full page) and with `headers={"HX-Request": "true"}` (fragment only);
  - permissions for every role and viewer type: owner, editor, viewer, member, friend, non-friend, anonymous;
  - privacy, including the group-grid exception;
  - each database constraint, by checking that bad rows raise `IntegrityError`;
  - POST-only endpoints (GET returns 405), and logged-out requests redirecting to login;
  - TMDB failure paths (`TMDBUnavailable`).
- **Coverage:** don't lower it. Aim for no untested branches in `core/permissions.py`, `catalog/tmdb.py` and the `services.py` modules.
- **No broken tests:** never delete, skip or weaken a failing test to make the suite pass. Fix the code, or ask the user if the test itself is wrong.

## 13. Git workflow

- **Branch:** work is on `master` (the only branch). There's **no remote yet**, so don't push. Push only once the user adds a remote and asks.
- **Commit only when the user asks, or approves the phase.**
  - Use one commit per completed phase, with the plan's **Git checkpoint** message.
  - End commit messages with the `Co-Authored-By` line from the session's attribution instructions.
- **Before committing:**
  - all tests pass;
  - you've reviewed the staged changes;
  - there are no secrets and no unrelated files;
  - you stage files by name, not `git add -A` blindly.
- **Don't commit** `.claude/`, `REFLECTION.md` or other files the user hasn't asked for.
- **Updating `PROMPTS.md` after every AI session:**
  - Add an entry at the bottom. If the file defines its own format, use it. Otherwise use this:
    ```
    ## <YYYY-MM-DD>: <short session title>
    **Phase:** <phase number/name or "planning">
    **Prompts:** <the user's main requests, summarized>
    **Outcome:** <what was built or decided, files changed, tests run and their results>
    **Follow-ups:** <open questions or next steps>
    ```
  - Never include secrets.
  - Commit `PROMPTS.md` with the phase, or on its own when the user asks.

## 14. Using the existing Claude skills (`.claude/skills/`)

| Skill | When to use it in this project |
|---|---|
| `/implement` | **The main way to build a phase.** Invoke it as `/implement @prd/entertainment-tracker.md @IMPLEMENTATION_PLAN.md implement phase <N>`. **Project adjustments to its steps:** see below the table. |
| `tdd` | Called by `/implement`, or used directly: pick ≤3 behaviors, red → green, and stop for approval at each step. |
| `/grill-me` | Before a phase, when its requirements are unclear or a new decision is needed. Use it to settle that decision before coding. |
| `/prototype` | Only for an unresolved **design** question, such as the empty dashboard or the title detail layout. Output goes in `prototypes/` and is never production code. |
| `/research` | When a technical fact is unknown (a library behavior, a TMDB endpoint). Add findings to `RESEARCH.md` with sources. |
| `/to-prd`, `/prd-to-plan` | Only if the user asks to change scope; then update the PRD and plan, not code. |
| `/handoff` | At the end of a long session or before switching contexts. It writes `HANDOFF.md` without secrets. |

**Project adjustments to `/implement`:**
- **Its "pytest and ruff" step:** this project uses `python manage.py check` plus `python manage.py test` (and coverage). Ruff isn't installed; don't add it without approval.
- **Its "commit and push" step:** commit only after the user approves the phase, and don't push, because there's no remote.
- **Its "Update PROMPTS.md" step:** use the format in "Git workflow" above.

## 15. Requirements for completing each implementation phase

A phase is complete only when **all** of these are true. Report each to the user:

1. **Scope:** only that phase's tasks were done, and its "Files" list matches what changed. Anything extra is explained or reverted.
2. **Migrations:** any needed migrations were created, applied and checked with `python manage.py makemigrations --check`, which should report no changes.
3. **Tests:**
   - the TDD behaviors went through red → green with approval;
   - every test listed for the phase exists;
   - `python manage.py check` and `python manage.py test` pass;
   - the coverage report has been reviewed.
4. **Browser verification:** the phase's steps were worked through with `python manage.py runserver`, and the user received clear steps to confirm them, including any setup such as `TMDB_TOKEN`.
5. **Acceptance criteria:** every checkbox in the phase is met, and the report shows how.
6. **Security:** no secrets in the changes, and the CSRF, POST-only and permission rules are followed.
7. **`PROMPTS.md`** is updated for the session.
8. **User approval:** the user has approved the phase. Then commit with the plan's checkpoint message. **Stop and wait** for approval before starting the next phase.
