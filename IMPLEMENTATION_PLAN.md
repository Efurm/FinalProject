# Implementation Plan: Watchparty

> **Source PRD:** `prd/entertainment-tracker.md`, with technical decisions from `RESEARCH.md` and the UI convention from `PROTOTYPE.md` (Version A, "Control Room").
> **Written:** 2026-12-10. No features have been implemented yet.

This plan builds Watchparty in **13 small phases**. Each phase is a thin vertical slice: model, migration, view, template and tests together. You can run it in the browser and test it on its own before the next phase starts.

- **Phases 0–4 produce a working MVP:** sign up, search, track titles and see your dashboard.
- **Phases 5–12** add the social features on top.

### The five application workflows

| Workflow | Phases |
|---|---|
| 1. User accounts (registration, login, profiles, privacy) | 0, 1, 7 |
| 2. Watched lists (search, tracking, statuses, ratings, dashboard, browse) | 2, 3, 4, 5 |
| 3. Friends (requests, friendships, titles in common) | 6, 7 |
| 4. Collaborative lists (lists, members, roles, visibility) | 8, 9 |
| 5. Watch groups (groups, invites, shared list, member grid) | 10, 11 |

Phase 12 finishes and verifies everything together.

### How to use this plan

- Do the phases **in order**. Each phase lists what it depends on.
- A phase is **done** when:
  - all its automated tests pass (`python manage.py test`);
  - its browser checks work;
  - every acceptance box is ticked.
- Then commit, using the checkpoint message given.
- Mock TMDB in every automated test. The real API is used only during browser checks.

---

## Architectural decisions (apply to every phase)

### Stack (from RESEARCH.md)

- **Language and framework:** Python 3.14, Django `>=6.1,<6.2`, SQLite.
- **Frontend:** Django templates plus htmx 2, served by django-htmx's `{% htmx_script %}`.
- **Python packages:** exactly three are added: `django-htmx`, `httpx` and `coverage`. They're pinned in `requirements.txt`.
- **Not used:** no JavaScript framework, CSS framework, pytest, factory_boy or python-dotenv.
- **Virtual environment:** the project gets its own at `.venv/`, which `.gitignore` already excludes.

### Project layout and app ownership

| App / folder | Owns |
|---|---|
| `config/` | Settings, root URLs, WSGI/ASGI |
| `core/` | Base layout, home (landing and dashboard), about, sidebar badge counts (context processor), the shared **`permissions.py`** module, shared template partials and template filters |
| `accounts/` | The custom `User` model and manager, sign-up, login and logout wiring, profile pages, the privacy setting |
| `catalog/` | The `MediaItem` model, the **TMDB client module** (the only code that talks to TMDB), search, browse, title detail, the image URL filter |
| `tracking/` | The `WatchEntry` model, status and rating endpoints, My Titles |
| `friends/` | The `FriendRequest` model, the Friends page, the `friends_of()` helper |
| `lists/` | The `WatchList`, `ListMembership` and `ListItem` models, list pages, members, items, the "Add to list" menu |
| `groups/` | The `WatchGroup`, `GroupMembership` and `GroupInvite` models, group pages, invites, the member grid |
| `templates/` | `base.html` (the Version A shell) and app template folders |
| `static/` | `css/watchparty.css` (ported from prototype Version A) and `img/` (TMDB logo) |

Each app keeps its tests in a `tests/` package, for example `tracking/tests/test_models.py` and `tracking/tests/test_views.py`.

### Models and relationships (final shape; each is created in the phase noted)

- **`accounts.User(AbstractUser)`** (Phase 0)
  - Adds `activity_visibility` (`friends` by default, or `only_me`).
  - `UniqueConstraint(Lower("username"))`.
  - A custom manager whose `get_by_natural_key` uses `username__iexact`.
  - `AUTH_USER_MODEL = "accounts.User"`.
- **`catalog.MediaItem`** (Phase 3)
  - Fields: `media_type` (`movie`/`tv`), `tmdb_id`, `title`, `poster_path`, `release_date`, `is_anime`, `last_fetched_at`.
  - Unique on (`media_type`, `tmdb_id`).
- **`tracking.WatchEntry`** (Phase 3; `completed_at` and the rating rules arrive in Phase 4)
  - Fields: `user` → User, `media_item` → MediaItem, `status`, `rating` (1–10 or null), `completed_at`, `updated_at`.
  - Unique on (`user`, `media_item`). A check keeps the rating in 1–10. Indexed on (`user`, `status`).
- **`friends.FriendRequest`** (Phase 6)
  - Fields: `from_user`, `to_user`, `status` (`pending`/`accepted`), `created_at`.
  - A check blocks self-friending. A unique rule on (`Least`, `Greatest`) blocks duplicate pairs in either direction.
- **`lists.WatchList`** (Phase 8)
  - Fields: `owner`, `name`, `visibility` (`private`/`friends`/`public`), `created_at`, `group` (nullable one-to-one → `WatchGroup`, `related_name="shared_list"`; the field is added in Phase 10).
  - Unique on (`owner`, `Lower(name)`).
- **`lists.ListMembership`** (Phase 8): `watchlist`, `user`, `role` (`owner`/`editor`/`viewer`); unique on (`watchlist`, `user`).
- **`lists.ListItem`** (Phase 8)
  - Fields: `watchlist`, `media_item`, `added_by` (nullable, `SET_NULL`), `added_at`, `note` (up to 200 characters; used from Phase 9).
  - Unique on (`watchlist`, `media_item`).
- **`groups.WatchGroup`** (Phase 10): `name`, `description`, `created_by`, `created_at`; unique on (`created_by`, `Lower(name)`).
- **`groups.GroupMembership`** (Phase 10)
  - Fields: `group`, `user`, `role` (`admin`/`member`), `joined_at`.
  - Unique on (`group`, `user`), plus the partial rule `one_admin_per_group`.
- **`groups.GroupInvite`** (Phase 10)
  - Fields: `group`, `invited_user`, `invited_by`, `status` (`pending`/`accepted`/`declined`), `created_at`.
  - A partial unique rule on (`group`, `invited_user`) where the status is `pending`.

**One change from RESEARCH.md: where the shared-list link lives.** `RESEARCH.md` sketched `WatchGroup.shared_list` as a one-to-one field on the group. This plan puts the link on the **list** side instead (`WatchList.group`, `on_delete=CASCADE`). The reason is that the PRD requires deleting a group to also delete its shared list.

- **Why the original placement fails:** when an admin deletes a user, Django removes that user's groups with a bulk delete, which skips each model's own `delete()` method. Code written there to remove the shared list would never run, leaving orphaned shared lists behind.
- **Why this placement works:** with the link on the list side, the database deletes the shared list automatically whenever its group is deleted, whichever way the group is deleted.
- **What it doesn't change:** `group.shared_list` still reads the same way in code and templates.

**Deletion rules.** Every foreign key to `User` uses `CASCADE`, except `ListItem.added_by`, which uses `SET_NULL`.

### URLs (named and namespaced; lists and groups use integer primary keys, profiles use the username)

| Path | Name | Phase |
|---|---|---|
| `/` | `core:home`: public landing page when logged out, dashboard when logged in | 0 / 4 |
| `/about/` | `core:about` | 0 |
| `/accounts/signup/`, `/accounts/login/`, `/accounts/logout/` (POST) | `accounts:signup`, `login`, `logout` | 1 |
| `/u/<username>/` | `accounts:profile` | 7 |
| `/u/<username>/privacy/` (POST, own profile only) | `accounts:privacy` | 7 |
| `/search/?q=&page=` | `catalog:search` (one view for the dropdown and the full page) | 2 |
| `/browse/?tab=all\|movie\|tv\|anime&page=` | `catalog:browse` | 5 |
| `/title/<media_type>/<tmdb_id>/` | `catalog:detail` | 5 |
| `/titles/?status=` | `tracking:my_titles` | 3 |
| `/titles/<media_type>/<tmdb_id>/status/` (POST) | `tracking:set_status` | 3 |
| `/titles/<media_type>/<tmdb_id>/untrack/` (POST) | `tracking:untrack` | 3 |
| `/titles/<media_type>/<tmdb_id>/rating/` (POST) | `tracking:set_rating` | 4 |
| `/friends/` | `friends:index` | 6 |
| `/friends/request/` (POST) | `friends:send` | 6 |
| `/friends/requests/<pk>/accept/` and `/decline/` (POST) | `friends:accept`, `friends:decline` | 6 |
| `/friends/<username>/unfriend/` (POST) | `friends:unfriend` | 6 |
| `/lists/`, `/lists/new/`, `/lists/<pk>/`, `/lists/<pk>/edit/`, `/lists/<pk>/delete/` (POST) | `lists:index`, `create`, `detail`, `edit`, `delete` | 8 |
| `/lists/menu/<media_type>/<tmdb_id>/` (GET fragment) | `lists:add_menu` | 8 |
| `/lists/<pk>/items/` (POST add), `/lists/<pk>/items/<item_pk>/remove/` (POST) | `lists:add_item`, `lists:remove_item` | 8 |
| `/lists/<pk>/items/<item_pk>/note/` (POST) | `lists:edit_note` | 9 |
| `/lists/<pk>/members/` (POST add), `/lists/<pk>/members/<user_pk>/role/` and `/remove/` (POST), `/lists/<pk>/leave/` (POST), `/lists/<pk>/visibility/` (POST) | `lists:add_member`, `change_role`, `remove_member`, `leave`, `visibility` | 9 |
| `/groups/`, `/groups/new/` | `groups:index`, `groups:create` | 10 |
| `/groups/<pk>/invite/` (POST), `/groups/invites/<pk>/accept/` and `/decline/` (POST) | `groups:invite`, `accept_invite`, `decline_invite` | 10 |
| `/groups/<pk>/` | `groups:detail` | 11 |
| `/groups/<pk>/grid/` (GET fragment) | `groups:grid` | 11 |
| `/groups/<pk>/leave/`, `/groups/<pk>/members/<user_pk>/remove/`, `/groups/<pk>/delete/` (all POST) | `groups:leave`, `remove_member`, `delete` | 11 |

`<media_type>` is limited to `movie` or `tv`; anything else returns 404.

### Authentication and authorization

- **Login required by default:** `LoginRequiredMiddleware` (added in Phase 1). Only home, about, sign-up and login are public (`@login_not_required`).
- **Object checks:** all object-level and privacy checks live in **`core/permissions.py`** as plain functions:
  - `can_see_activity(viewer, owner)`;
  - `can_view_list`, `can_edit_list`, `can_manage_list`;
  - `is_group_member`, `is_group_admin`.

  Each phase adds the functions it needs.
- **Failures:** anything a user may not see returns **404**, achieved by filtering querysets. A forbidden write on something the user *can* see returns **403**.
- **Writes:** every change is a **POST**. The CSRF token travels with htmx requests through `<body hx-headers='{"x-csrftoken": "{{ csrf_token }}"}'>`.

### htmx conventions

- **Fragments and full pages:** views check `request.htmx`. They return a **template partial** (Django 6 `{% partialdef %}`, rendered as `"template.html#partial"`) for htmx requests and the full page otherwise. Views that do this send `Vary: HX-Request`.
- **Row updates:** row actions swap `outerHTML` on the row, or use `hx-swap="delete"` when a row is removed. Counts and badges update with `hx-swap-oob`.
- **Leaving the page:** after deleting a list or group, the view returns django-htmx's `HttpResponseClientRedirect`.
- **No custom JavaScript:** status and rating menus use `<details>` dropdowns containing `hx-post` buttons.

### Shared UI building blocks (from PROTOTYPE.md)

These are reusable template partials in `core`, created when first needed:

- the **status pill** (with its menu);
- the **type tag** (Movie, TV or Anime);
- the **rating badge** (with its picker);
- the **"+ List" button**;
- the **poster image**.

Status colors are watching blue, planned gray, completed green and dropped red, with a violet accent on the dark theme.

### Settings added over time

- `AUTH_USER_MODEL`
- `LOGIN_URL`, `LOGIN_REDIRECT_URL`, `LOGOUT_REDIRECT_URL`
- `TMDB_TOKEN = os.environ.get("TMDB_TOKEN", "")`
- `TMDB_BASE_URL`
- `MEDIA_REFRESH_DAYS = 30`
- `GROUP_MAX_MEMBERS = 20`
- the default `LocMemCache`

### Layout questions still open (they don't block any phase)

- **"Watching" shown twice:** the dashboard's "Continue watching" and the first "My titles" tab show the same titles. Phase 4 keeps the prototype's behavior; change it then if you decide otherwise.
- **The new-user dashboard:** it isn't designed. Phases use plain empty-state text, such as "Nothing here yet. Search for a title to start tracking."

---

## Phase 0: Project setup, custom user model and page layout

**Workflow:** 1 (Accounts) · **PRD stories:** 6, 77 (footer notice)

**Objective:** a running Django project with the custom user model in place **before the first migration**, the Version A layout, and a working test and coverage setup.

**Features:**
- the public home and about pages inside the sidebar layout;
- the TMDB notice in the footer;
- the admin site with the custom `User`.

**Tasks:**
1. Create the virtual environment: `python -m venv .venv`, then activate it (`.venv\Scripts\Activate.ps1`).
2. Install the dependencies:
   ```
   pip install "Django>=6.1,<6.2" django-htmx httpx coverage
   pip freeze > requirements.txt
   ```
   Keep only the four packages and their dependencies in `requirements.txt`.
3. Create the project: `django-admin startproject config .`
4. Create the apps `core` and `accounts`.
5. Write `accounts.User(AbstractUser)`:
   - the `activity_visibility` field, using `TextChoices` with a default of `friends`;
   - `Meta.constraints = [UniqueConstraint(Lower("username"), name="unique_username_ci")]`;
   - a `UserManager` subclass whose `get_by_natural_key` uses `username__iexact`.
6. In settings:
   - set `AUTH_USER_MODEL`;
   - add the apps and `django_htmx`, and add `django_htmx.middleware.HtmxMiddleware`;
   - set up the template `DIRS` and static files;
   - add `TMDB_TOKEN` from the environment.
7. Register `User` in the admin with `UserAdmin`, adding `activity_visibility` to its fieldsets.
8. Run `python manage.py makemigrations accounts` **before** any `migrate`, then run `python manage.py migrate`.
9. Port prototype Version A's styles into `static/css/watchparty.css`: the variables, sidebar, cards, pills, tags, buttons and tables. Don't copy the prototype's JavaScript.
10. Build `templates/base.html`, the Version A shell:
    - the sidebar with the brand and the six navigation links (Home, Browse, My Titles, Lists, Friends, Groups). Links for pages not built yet are shown dimmed and not clickable; each later phase turns its link on.
    - a top bar with an empty slot for search;
    - a content block;
    - a footer with "About Watchparty" and the notice "Watchparty uses TMDB and the TMDB APIs but is not endorsed, certified, or otherwise approved by TMDB." The TMDB mark stays a placeholder until Phase 12.
    - `{% htmx_script %}` and the CSRF `hx-headers` on `<body>`.
11. Create the `core` views: `home` (a landing page for now) and `about` (what the app is, plus TMDB credit).

**Files:**
- **Created:**
  - `.venv/` (ignored by Git), `requirements.txt`, `manage.py`, `config/*`;
  - `core/` (`apps.py`, `views.py`, `urls.py`, `tests/`);
  - `accounts/` (`models.py`, `managers.py`, `admin.py`, `apps.py`, `tests/`, `migrations/0001_initial.py`);
  - `templates/base.html`, `templates/core/home.html`, `templates/core/about.html`;
  - `static/css/watchparty.css`.
- **Modified:** none of the existing files.

**Models and migrations:** `accounts.User`, in `accounts/migrations/0001_initial.py`. It must be the first migration applied.

**Dependencies:** none.

**Automated tests:**
- `accounts/tests/test_models.py`:
  - creating `MayaChen` and then `mayachen` raises `IntegrityError`;
  - `activity_visibility` defaults to `friends`;
  - `User.objects.get_by_natural_key("MAYACHEN")` returns `MayaChen`.
- `core/tests/test_views.py`:
  - `/` and `/about/` return 200 and use `base.html`;
  - the response contains the htmx script tag, the `x-csrftoken` header attribute and the exact TMDB notice.

**Browser verification:**
1. Run `python manage.py runserver`, then open http://127.0.0.1:8000/. The dark sidebar layout appears with the Watchparty brand, the six navigation items (unbuilt ones dimmed) and the footer notice.
2. Open `/about/`.
3. Run `python manage.py createsuperuser`, then log in at `/admin/`. You can see the Users list and the "Activity visibility" field.
4. In the admin, try creating a second user with the same username but different capitals. It's rejected.

**Acceptance criteria:**
- [ ] `python manage.py check` reports no issues, and `python manage.py test` passes.
- [ ] `accounts.0001_initial` is the first migration, and `AUTH_USER_MODEL = "accounts.User"`.
- [ ] Usernames are unique regardless of capitals at the database level.
- [ ] The layout matches prototype Version A's shell: sidebar, top bar, cards, footer.
- [ ] `coverage run --branch --source=. manage.py test && coverage report` runs.

**Git checkpoint:** `Set up Django project, custom user model, and base layout`

---

## Phase 1: Sign up, log in, log out

**Workflow:** 1 (Accounts) · **PRD stories:** 1, 2, 3, 4, 5, 7, 8

**Objective:** people can create an account and log in and out, and every page except the public ones requires login.

**Features:**
- sign-up with a username and password;
- login that ignores capitals;
- logout by POST from the account menu;
- the login-required default;
- password reset by an admin.

**Tasks:**
1. Write `accounts/forms.py` with `SignUpForm(UserCreationForm)`:
   - `class Meta(UserCreationForm.Meta): model = User`;
   - replace the duplicate-username error message with "That username is taken." The inherited `clean_username` already rejects usernames that differ only in capitals.
2. Create the sign-up view, which logs the user in after sign-up and redirects to `core:home`. Wire up the URLs for the built-in `LoginView` and `LogoutView` under `/accounts/`.
3. In settings:
   - set `LOGIN_URL = "accounts:login"`, `LOGIN_REDIRECT_URL = "core:home"` and `LOGOUT_REDIRECT_URL = "core:home"`;
   - add `django.contrib.auth.middleware.LoginRequiredMiddleware` after `AuthenticationMiddleware`.
4. Mark `home`, `about` and `signup` with `@login_not_required`. Check that the login view is reachable while logged out, to avoid a redirect loop.
5. Create the templates `accounts/signup.html` and `registration/login.html` in the Version A style.
6. Add the sidebar account area. When logged in, it shows the username and a menu (a `<details>` dropdown) containing a **Log out** button inside `<form method="post">`. When logged out, it shows "Log in" and "Sign up" links.
7. Make `core:home` show the landing page to anonymous users and a simple "Welcome back, {username}" page to logged-in users. The real dashboard comes in Phase 4.

**Files:**
- **Created:** `accounts/forms.py`, `accounts/views.py`, `accounts/urls.py`, `templates/accounts/signup.html`, `templates/registration/login.html`, `accounts/tests/test_auth.py`.
- **Modified:** `config/settings.py`, `config/urls.py`, `core/views.py`, `templates/base.html`, `templates/core/home.html`.

**Models and migrations:** none.

**Dependencies:** Phase 0.

**Automated tests (`accounts/tests/test_auth.py`):**
- **Sign-up:**
  - a valid sign-up creates the user, logs them in and redirects home;
  - signing up `mayachen` when `MayaChen` exists shows "That username is taken" and creates no user;
  - mismatched or weak passwords show errors;
  - the sign-up form has no email field.
- **Login:**
  - logging in as `mayachen` with `MayaChen`'s password succeeds;
  - a wrong password fails.
- **Logout:** POST to logout ends the session; GET to logout returns 405.
- **Login required:**
  - use a test-only URL setup (`@override_settings(ROOT_URLCONF=...)`) with a plain view;
  - an anonymous request redirects to `/accounts/login/?next=...`;
  - `/`, `/about/`, `/accounts/signup/` and `/accounts/login/` are reachable while logged out.
- **Display:** the username shows with its original capitals in the sidebar.

**Browser verification:**
1. Sign up as `MayaChen`. You land home, logged in, and the sidebar shows "MayaChen."
2. Log out with the account menu, then log in as `mayachen`. It works.
3. Log out, then try to sign up as `MAYACHEN`. You see "That username is taken."
4. Logged out, type `/admin/` or any made-up protected URL. You're redirected to login.
5. In `/admin/` as the superuser, open a user and use "Change password." Then log in as that user with the new password (story 8).

**Acceptance criteria:**
- [ ] Sign-up asks only for a username and two passwords.
- [ ] Usernames that differ only in capitals can't both exist, and login ignores capitals.
- [ ] Logout works only by POST.
- [ ] Every page except home, about, sign-up and login requires login.
- [ ] All tests pass.

**Git checkpoint:** `Add sign up, case-insensitive login, and logout`

---

## Phase 2: TMDB client and search

**Workflow:** 2 (Watched lists) · **PRD stories:** 16, 17, 18, 19, 20, 23

**Objective:** a logged-in user can search TMDB from any page. Results drop down while typing, and Enter opens a full, bookmarkable results page. When TMDB fails, the user sees a friendly message.

**Features:**
- the TMDB client module;
- the search dropdown;
- the full `/search/` page with paging;
- the TMDB image filter;
- the outage message.

**Tasks:**
1. Create the `catalog` app.
2. Write the TMDB client in `catalog/tmdb.py`:
   - An `httpx.Client` with `base_url="https://api.themoviedb.org/3"`, `headers={"Authorization": f"Bearer {settings.TMDB_TOKEN}"}` and `timeout=10`.
   - A `TMDBUnavailable` exception, raised on timeouts, connection errors, HTTP 429 and HTTP 5xx.
   - `search(query, page=1)`:
     - calls `/search/multi` with `include_adult=false` and `language=en-US`;
     - drops results whose `media_type` is `person`;
     - returns plain dictionaries with `media_type`, `tmdb_id`, `title`, `year`, `poster_path` and `is_anime`;
     - caches results with `cache.get_or_set` for about 10 minutes.
   - `get_configuration()`: caches the image `secure_base_url` and sizes for about 7 days.
   - **The anime rule:** genre 16 (Animation) **and** either origin country `JP` or original language `ja`. Write it as one helper and reuse it everywhere.
3. Add a `tmdb_image` template filter (`{{ poster_path|tmdb_image:"w185" }}`) that builds the URL from the cached configuration and falls back to a blank placeholder when there's no poster.
4. Write the search view, `catalog:search`:
   - **Empty `q`:** an empty fragment for htmx requests, and a full page with "Search for a title" otherwise.
   - **htmx request:** render `catalog/search.html#dropdown` with up to 8 results and a "See all results" link.
   - **Normal request:** render the full page with results and Previous/Next links using TMDB's `page` and `total_pages`.
   - **On `TMDBUnavailable`:** render "Search is unavailable right now. Try again in a minute." in both modes, with status 200.
   - Decorate the view with `vary_on_headers("HX-Request")`.
5. Put the search form in the `base.html` top bar:
   - `<form action="{% url 'catalog:search' %}" method="get">`;
   - an `<input type="search" name="q">` carrying `hx-get="{% url 'catalog:search' %}"`, `hx-trigger="input changed delay:500ms"`, `hx-target="#search-dropdown"` and `hx-indicator="#search-spinner"`;
   - **no** `hx-push-url`;
   - the dropdown container and the spinner.

   Pressing Enter submits the form normally.
6. Create the result row partial: poster, title, year and type tag (Movie, TV or Anime). The status pill is added in Phase 3.

**Files:**
- **Created:**
  - `catalog/` (`apps.py`, `tmdb.py`, `views.py`, `urls.py`, `templatetags/catalog_tags.py`, `tests/`);
  - `templates/catalog/search.html`, `templates/core/partials/type_tag.html`.
- **Modified:** `config/settings.py` (`catalog` and `TMDB_BASE_URL`), `config/urls.py`, `templates/base.html`, `static/css/watchparty.css` (dropdown).

**Models and migrations:** none.

**Dependencies:** Phases 0–1, because search requires login.

**Automated tests:**
- `catalog/tests/test_tmdb.py`, with `httpx.Client.get` patched so nothing goes over the network:
  - **The request:** sends the Bearer header and `include_adult=false` / `language=en-US`.
  - **Results:** `person` results are filtered out, and fields are mapped correctly.
  - **The anime rule:** true for genre 16 plus JP, and false for a Japanese live-action film.
  - **Failures:** a timeout, a 429 and a 500 each raise `TMDBUnavailable`.
  - **Caching:** a second identical search doesn't call HTTP again (clear the cache in `setUp`).
- `catalog/tests/test_views.py`, with `catalog.views.tmdb.search` patched:
  - **htmx request** (`headers={"HX-Request": "true"}`): returns only the dropdown fragment, with no `<html>` and at most 8 rows.
  - **Normal request:** returns the full page with `base.html` and paging links.
  - The response has `Vary: HX-Request`.
  - **Empty query:** returns an empty fragment.
  - **TMDB down:** the patch raises `TMDBUnavailable`, and the page shows the friendly message with status 200.
  - **Logged out:** redirects to login.
- `catalog/tests/test_tags.py`: `tmdb_image` builds `https://image.tmdb.org/t/p/w185/abc.jpg` from a mocked configuration, and returns the placeholder for an empty path.

**Browser verification:**
1. In PowerShell, run `setx TMDB_TOKEN "<your read access token>"`, open a **new** terminal, activate `.venv`, and run `runserver`.
2. Log in and type `frieren` in the top bar. After about half a second, the spinner shows and the dropdown lists *Frieren: Beyond Journey's End* with its poster and an **Anime** tag. The address bar doesn't change.
3. Press Enter. You're on `/search/?q=frieren` with the full results page. Refresh it, bookmark it, and use Next if there's more than one page.
4. Search for an actor's name. No people appear.
5. Stop the server, run `$env:TMDB_TOKEN="invalid"` in that terminal only, start the server and search. The friendly "Search is unavailable" message shows. Restart normally afterwards.

**Acceptance criteria:**
- [ ] Only `catalog/tmdb.py` contacts TMDB, and the token never appears in templates or committed files.
- [ ] The dropdown appears after a 500 ms pause without changing the address bar, and Enter opens the full page, which works on refresh.
- [ ] People and adult titles are excluded, and anime is tagged.
- [ ] TMDB failures show the friendly message, never an error page.
- [ ] All tests pass without network access.

**Git checkpoint:** `Add TMDB client and search dropdown with full results page`

---

## Phase 3: Track a title

**Workflow:** 2 (Watched lists) · **PRD stories:** 26, 27, 28, 34, 35

**Objective:** a user can set a status on any search result with one click, stop tracking it, and browse all their tracked titles by status.

**Features:**
- the `MediaItem` and `WatchEntry` models;
- status pills with a menu in search results;
- Stop tracking;
- the My Titles page with tabs.

**Tasks:**
1. Write `catalog.MediaItem` with its unique (`media_type`, `tmdb_id`) rule.
2. Add `get_movie(tmdb_id)` and `get_tv(tmdb_id)` to the TMDB client, cached for about 24 hours. They return the same fields as `search` plus `overview`, `genres` and runtime or season information.
3. Write a service, `catalog.services.get_or_create_media_item(media_type, tmdb_id)`:
   - it returns the existing row without contacting TMDB;
   - otherwise it fetches the details and creates the row;
   - it raises `TMDBUnavailable` if TMDB is down and the row doesn't exist yet.

   The title, poster and year always come from TMDB on the server, never from form fields the browser sends.
4. Write `tracking.WatchEntry` with the `user`, `media_item`, `status` (`TextChoices`), `rating` and `updated_at` fields:
   - `UniqueConstraint(user, media_item)`;
   - `CheckConstraint(condition=Q(rating__isnull=True) | Q(rating__gte=1, rating__lte=10))`;
   - `Index(fields=["user", "status"])`.

   The rating field exists now, but ratings are used from Phase 4.
5. Write `tracking:set_status` (POST with `status`):
   - it validates the status (400 if invalid) and the media type (404);
   - it gets or creates the `MediaItem`, then creates or updates the `WatchEntry`;
   - it returns the updated **status pill** partial.

   If TMDB is down for a brand-new title, it returns a small error fragment: "Couldn't add this title right now."
6. Write `tracking:untrack` (POST), which deletes the `WatchEntry` and returns the "+ Track" pill.
7. Create the status pill partial:
   - a `<details>` menu with Planned, Watching, Completed and Dropped buttons (`hx-post`, `hx-target` on the pill, `hx-swap="outerHTML"`) and "Stop tracking";
   - a dashed "+ Track" pill for untracked titles.
8. Add the pill to search result rows. The search view looks up the user's statuses for the TMDB IDs on screen in a single query.
9. Write `tracking:my_titles` (`/titles/?status=watching`, defaulting to watching):
   - status tabs with counts;
   - a table of rows with poster, title, year, type tag, status pill and updated time;
   - tabs use `hx-get` with `hx-push-url="true"`, because the URL also renders a full page.

   When a row's status changes to a different tab, the row is removed (`hx-swap="delete"`), and the tab counts update with an out-of-band swap.
10. Turn on the "My Titles" sidebar link.

**Files:**
- **Created:**
  - `catalog/models.py`, `catalog/services.py`, `catalog/migrations/0001_initial.py`, `catalog/admin.py`;
  - `tracking/` (`apps.py`, `models.py`, `views.py`, `urls.py`, `admin.py`, `tests/`, `migrations/0001_initial.py`);
  - `templates/tracking/my_titles.html`, `templates/core/partials/status_pill.html`.
- **Modified:** `catalog/tmdb.py`, `catalog/views.py`, `templates/catalog/search.html`, `config/settings.py`, `config/urls.py`, `templates/base.html`.

**Models and migrations:** `catalog.MediaItem` (`catalog 0001`) and `tracking.WatchEntry` (`tracking 0001`, which depends on `catalog 0001` and `accounts 0001`).

**Dependencies:** Phase 2, which provides the TMDB client and search results.

**Automated tests:**
- **Models:**
  - a duplicate `MediaItem` (same type and ID) raises `IntegrityError`;
  - a duplicate `WatchEntry` for the same user and title raises `IntegrityError`;
  - ratings of 0 and 11 raise `IntegrityError`.
- **`get_or_create_media_item`:**
  - an existing row → no TMDB call;
  - a missing row → it's created from mocked `get_movie`;
  - a missing row with TMDB down → `TMDBUnavailable`.
- **`set_status`:**
  - creates the entry, then updates it, so there's still one entry per user and title;
  - returns the pill fragment;
  - an invalid status returns 400, and an unknown media type returns 404;
  - GET returns 405, and logged-out requests redirect to login;
  - TMDB down for a new title returns the error fragment and creates nothing.
- **`untrack`:** deletes only the user's own entry.
- **`my_titles`:**
  - lists only the logged-in user's entries with the chosen status;
  - an htmx request returns only the table fragment;
  - the counts are correct.
- **Search:** the result rows show the user's existing status.

**Browser verification:**
1. Search `shogun` and set *Shōgun* to Watching in the dropdown. The pill turns blue without reloading the page.
2. Set three more titles to different statuses.
3. Open My Titles. The tabs show the right counts. On the Watching tab, change *Shōgun* to Completed: the row disappears and the counts update.
4. Open the Completed tab. *Shōgun* is there. Use "Stop tracking," and it's gone.
5. In `/admin/`, Media items lists the saved titles once each.

**Acceptance criteria:**
- [ ] A status can be set from search results and My Titles with one click and no full page reload.
- [ ] Each user has at most one status per title, enforced by the database.
- [ ] Title data comes from TMDB on the server, not from browser input.
- [ ] Stop tracking deletes the entry.
- [ ] All tests pass.

**Git checkpoint:** `Add title tracking with statuses and My Titles page`

---

## Phase 4: Ratings, completion dates and the MVP dashboard

**Workflow:** 2 (Watched lists) · **PRD stories:** 29, 30, 31, 32, 33 (plus the dashboard core)

**Objective:** completed and dropped titles can be rated, completion dates are recorded, and logged-in users get the real dashboard. **This phase completes the MVP.**

**Features:**
- the 1–10 rating picker;
- the automatic rating prompt;
- `completed_at`;
- the dashboard's Continue watching, Recently completed and My titles cards.

**Tasks:**
1. Add `completed_at` (nullable) to `WatchEntry` and write the migration.
2. Put the status change rules in **one** function, for example `tracking.services.set_status(user, media_item, status)`, used by both endpoints:
   - when the status becomes `completed`, set `completed_at` to now, unless it's already completed;
   - when it changes to anything else, set `completed_at` to null;
   - **never** change `rating`.
3. Write `tracking:set_rating` (POST with `rating` from 1 to 10, or empty to clear):
   - it's allowed only when the status is `completed` or `dropped`; otherwise it returns 400;
   - it doesn't change `completed_at`;
   - it returns the rating badge partial.
4. Create the rating badge and picker partial: "★ 9," or "☆ Rate" when empty, which opens a `<details>` grid of 1–10 buttons plus "Clear." It's shown **only** for completed and dropped entries, so a kept rating is hidden on Planned and Watching.
5. When `set_status` makes a title completed and it has no rating, the response includes the rating picker already open.
6. Build the logged-in dashboard at `core:home` (Version A layout):
   - **Continue watching:** a strip of up to 6 posters, status `watching`, newest `updated_at` first;
   - **My titles:** a card with status tabs, reusing the My Titles table partial;
   - **Recently completed:** up to 6 rows, newest `completed_at` first, with rating badges;
   - **Empty states:** plain text, as noted under "Layout questions still open."
7. Add the rating badge to the My Titles and search rows where it applies.

**Files:**
- **Created:** `tracking/services.py`, `tracking/migrations/0002_watchentry_completed_at.py`, `templates/core/partials/rating_badge.html`, `templates/core/dashboard.html`, `tracking/tests/test_services.py`, `core/tests/test_dashboard.py`.
- **Modified:** `tracking/models.py`, `tracking/views.py`, `tracking/urls.py`, `core/views.py`, `templates/tracking/my_titles.html`, `templates/catalog/search.html`, `templates/core/partials/status_pill.html`.

**Models and migrations:** `tracking 0002`, which adds `WatchEntry.completed_at`.

**Dependencies:** Phase 3.

**Automated tests:**
- **`completed_at`:**
  - it's set when the status becomes completed and cleared when it changes away;
  - setting completed again doesn't reset it;
  - changing the rating doesn't touch it.
- **Rating rules:**
  - a rating on planned or watching returns 400;
  - completed and dropped accept 1–10, and an empty value clears the rating;
  - the rating survives completed → watching → completed;
  - it's hidden in the watching row's HTML.
- **Rating prompt:** marking an unrated title completed returns a fragment containing the open picker.
- **Dashboard:**
  - Continue watching is ordered by `updated_at` and capped at 6;
  - Recently completed is ordered by `completed_at`, so re-rating an old title doesn't move it to the top;
  - only the user's own data appears;
  - a logged-out visit to `/` shows the landing page.

**Browser verification:**
1. Mark *Dune: Part Two* Completed. The rating picker opens. Choose 9, and "★ 9" appears.
2. Log in, open the dashboard and check the sections. Continue watching shows your Watching titles; Recently completed shows *Dune* at the top.
3. Rate a title you completed earlier. Its place in Recently completed doesn't change.
4. Change *Dune* to Watching. The rating disappears. Change it back to Completed, and "★ 9" returns.
5. Try rating a Planned title. No rating control is offered.
6. **MVP check:** a new user can sign up, search, track titles, rate them and see the dashboard, all without errors.

**Acceptance criteria:**
- [ ] Ratings work only on completed and dropped titles, are never deleted by status changes, and are hidden on other statuses.
- [ ] `completed_at` is managed automatically and drives Recently completed.
- [ ] The logged-in home page is the Version A dashboard with the three tracking cards.
- [ ] All tests pass. **The MVP is usable from start to finish.**

**Git checkpoint:** `Add ratings, completion dates, and MVP dashboard`. Optionally tag it: `git tag mvp`.

---

## Phase 5: Title details and Browse (including Anime)

**Workflow:** 2 (Watched lists) · **PRD stories:** 21, 22, 24, 25

**Objective:** every title has a detail page that still works when TMDB is down, and users can browse popular titles by type, including anime.

**Features:**
- the title detail page;
- the 30-day `MediaItem` refresh;
- the TMDB-outage fallback;
- Browse with All, Movies, TV and Anime tabs.

**Tasks:**
1. Write the detail view, `catalog:detail`:
   - it calls `get_movie` or `get_tv` and shows the poster, title, year, type tag, overview, genres and runtime or season count, plus the status pill and rating badge;
   - a "+ List" button is added in Phase 8;
   - **fallback:** on `TMDBUnavailable`, if a `MediaItem` exists, show its title, poster and year with "Full details are unavailable right now"; otherwise show a friendly "This title can't be loaded right now" page;
   - **refresh:** after a successful fetch, if a `MediaItem` exists and `last_fetched_at` is older than `MEDIA_REFRESH_DAYS` (30), update its stored fields and `last_fetched_at`. A failed refresh is skipped silently.
2. Link every title (search rows, My Titles rows, dashboard posters) to its detail page.
3. Add `trending()` (`/trending/all/week`), `discover(media_type, page)` (popular) and `discover_anime(media_type, page)` (`with_genres=16&with_origin_country=JP`) to the TMDB client, each cached and raising `TMDBUnavailable` the same way.
4. Write `catalog:browse` (`/browse/?tab=all|movie|tv|anime&page=`):
   - **All:** trending;
   - **Movies** and **TV:** popular;
   - **Anime:** a TV/Movies toggle, defaulting to TV.

   It shows a poster grid with status pills. Tabs and paging use `hx-get` with `hx-push-url`. The friendly message appears on failure.
5. Turn on the "Browse" sidebar link.
6. Confirm the outage rule: the dashboard, My Titles and all non-catalog pages never call TMDB.

**Files:**
- **Created:** `templates/catalog/detail.html`, `templates/catalog/browse.html`, `catalog/tests/test_detail.py`, `catalog/tests/test_browse.py`.
- **Modified:** `catalog/tmdb.py`, `catalog/views.py`, `catalog/urls.py`, `catalog/services.py` (the refresh helper), `templates/base.html`, and the row and poster partials (links).

**Models and migrations:** none (`MediaItem.last_fetched_at` already exists).

**Dependencies:** Phases 2–4.

**Automated tests:**
- **Detail page:**
  - it renders TMDB data (mocked), showing the status pill and rating badge when tracked;
  - **fallback:** TMDB down with a stored `MediaItem` shows the stored basics and the notice; TMDB down with no row shows the friendly page; neither returns a 500.
  - **refresh:** an item more than 30 days old is updated, a recent item isn't touched, and a refresh failure is swallowed.
  - an unknown media type returns 404.
- **Browse:**
  - each tab calls the right client function (patched);
  - the Anime toggle passes the right media type;
  - an htmx request returns only the grid fragment, with `Vary: HX-Request`;
  - TMDB down shows the friendly message.
- **Outage rule:** with every `catalog.tmdb` function patched to raise, the dashboard and My Titles still return 200 with their data.

**Browser verification:**
1. Click a title in search. The detail page shows its overview and genres. Change the status there.
2. Open Browse and switch tabs. The URL changes and the back button works. On Anime, toggle between TV and Movies.
3. Simulate an outage with `$env:TMDB_TOKEN="invalid"` and restart:
   - a title you've tracked shows its basics with the notice;
   - an untracked title shows the friendly page;
   - the dashboard and My Titles still work normally.

**Acceptance criteria:**
- [ ] Every title links to a working detail page.
- [ ] During an outage, only search, browse and detail are affected, and each shows a friendly fallback.
- [ ] Stored titles refresh after 30 days.
- [ ] Browse's Anime tab lists Japanese animation for TV and movies.
- [ ] All tests pass.

**Git checkpoint:** `Add title detail page, outage fallbacks, and Browse with Anime tab`

---

## Phase 6: Friend requests and friendships

**Workflow:** 3 (Friends) · **PRD stories:** 36, 37, 38, 39, 40, 41, 42, 43, 45, 46

**Objective:** users can connect as friends by exact username, manage requests, and unfriend.

**Features:**
- the `FriendRequest` model with its database rules;
- the Friends page;
- the sidebar badge for incoming requests.

**Tasks:**
1. Create the `friends` app and write `FriendRequest`:
   - `CheckConstraint(condition=~Q(from_user=F("to_user")), name="no_self_friend")`;
   - `UniqueConstraint(Least("from_user","to_user"), Greatest("from_user","to_user"), name="unique_friend_pair")`.
2. Write the `friends_of(user)` helper, which returns the users with an accepted request in either direction, and an `are_friends(a, b)` helper.
3. Write `friends:send` (POST with `username`), looking the name up with `username__iexact`. It handles each case:

   | Case | Result |
   |---|---|
   | Not found | "No user with that username" |
   | Yourself | "You can't friend yourself" |
   | Already friends | "You're already friends" |
   | Your pending request exists | "Request already pending" |
   | **Their pending request to you exists** | Accept it, and say "You and X are now friends" |
   | Otherwise | Create a pending request |

4. Write `friends:accept` and `friends:decline`:
   - only the recipient may act; anyone else gets 404;
   - accept sets the status to accepted;
   - decline **deletes** the row.
5. Write `friends:unfriend` (POST), which deletes the accepted row from either side. The confirmation text reads: "You'll stay in any shared lists or groups. Leave them separately if you want."
6. Build the Friends page (`friends:index`) with these sections:
   - the "Add a friend" box (exact username);
   - incoming requests with Accept and Decline;
   - outgoing pending requests;
   - your friends with Unfriend.

   Forms use `hx-post` and swap their section, and the badge updates with an out-of-band swap.
7. Write the `core.context_processors.nav_counts` context processor, which gives the incoming pending count to the sidebar badge on Friends.
8. Turn on the "Friends" sidebar link. There's **no** user browsing or partial search anywhere.

**Files:**
- **Created:** `friends/` (`apps.py`, `models.py`, `selectors.py`, `views.py`, `urls.py`, `forms.py`, `admin.py`, `tests/`, `migrations/0001_initial.py`), `templates/friends/index.html`, `core/context_processors.py`.
- **Modified:** `config/settings.py` (the app and context processor), `config/urls.py`, `templates/base.html`.

**Models and migrations:** `friends.FriendRequest` (`friends 0001`).

**Dependencies:** Phase 1, for users and login.

**Automated tests:**
- **Database rules** (each raises `IntegrityError`):
  - a self-request;
  - a duplicate A→B;
  - B→A when A→B exists.
- **Sending:** the username is matched ignoring capitals, and each case in the table above returns its message and creates the right rows. A crossed request accepts the existing one, leaving a single row.
- **Accept and decline:**
  - only the recipient can act (404 for others);
  - decline deletes the row, and the pair can send a new request afterwards.
- **Unfriend:**
  - it works from either side and deletes only the friendship;
  - a new request can be sent afterwards.
- **Helpers and badge:**
  - `friends_of` returns friends in both directions and excludes pending requests;
  - the badge count shows on every page;
  - logged-out requests redirect, and every write is POST-only.

**Browser verification:**

Use two browsers, or one normal window and one private window, logged in as two different users.

1. As Maya, send a request to `SAMOKAFOR`. Sam's sidebar shows a red badge saying 1.
2. As Sam, accept it. Both Friends pages list each other.
3. Unfriend, then have both users send a request to each other at about the same time. The second send makes them friends immediately.
4. Try a misspelled name, then your own name. You see the right messages.

**Acceptance criteria:**
- [ ] Requests are sent by exact username (capitals ignored), and there's no way to browse users.
- [ ] The database blocks self-requests and duplicates in either direction.
- [ ] Crossed requests become a friendship automatically.
- [ ] Declining and unfriending delete the row, so new requests are possible later.
- [ ] Badges show pending counts. All tests pass.

**Git checkpoint:** `Add friend requests, friendships, and Friends page`

---

## Phase 7: Profiles, privacy and friends on the dashboard

**Workflow:** 1 (Accounts) and 3 (Friends) · **PRD stories:** 9, 10, 11, 12, 13, 14, 15, 44

**Objective:** every user has a profile page, users control who sees their activity, and the dashboard shows what friends are watching.

**Features:**
- profile pages;
- the privacy setting;
- `can_see_activity`;
- titles in common;
- the dashboard Friends card.

**Tasks:**
1. Write `core/permissions.py` with `can_see_activity(viewer, owner)`. It returns True if they're the same user, or if they're friends and `owner.activity_visibility == "friends"`.
2. Write the profile view, `accounts:profile` (`/u/<username>/`, looked up ignoring capitals, 404 if not found). It shows:
   - the username, with its original capitals;
   - **the friend action:** Send request, Request pending, Accept (if they asked you) or Unfriend, reusing the Phase 6 endpoints;
   - **when `can_see_activity`:** their tracked titles by status, with ratings where allowed, and the **titles in common** (both completed);
   - **otherwise**, for friends with "Only me": "This user's activity is private";
   - **for non-friends:** only the username and the Send request button. Public lists are added in Phase 9.
3. On your own profile, show a privacy form: radio buttons for "Friends" and "Only me," posting to `accounts:privacy`. Only the owner can post; anyone else gets 404.
4. Write the `titles_in_common(a, b)` helper: titles both users marked completed.
5. Add the dashboard **Friends** card (Version A):
   - pending incoming requests at the top, with Accept and Decline;
   - then each friend, showing a link to their profile, posters of what they're watching now (if visible, otherwise "Activity is private") and "N in common" (hidden if private).
6. Add "Profile" to the sidebar account menu, and link usernames throughout to profiles.

**Files:**
- **Created:** `core/permissions.py`, `templates/accounts/profile.html`, `accounts/tests/test_profile.py`, `core/tests/test_permissions.py`, `templates/core/partials/friends_card.html`.
- **Modified:** `accounts/views.py`, `accounts/urls.py`, `accounts/forms.py` (the privacy form), `friends/selectors.py`, `core/views.py`, `templates/core/dashboard.html`, `templates/base.html`.

**Models and migrations:** none (`activity_visibility` has existed since Phase 0).

**Dependencies:** Phases 4 and 6.

**Automated tests:**
- **`can_see_activity`**, checking every case:
  - self → yes;
  - a friend with "Friends" → yes;
  - a friend with "Only me" → no;
  - a non-friend with either setting → no.
- **Profile:**
  - each viewer type sees exactly the sections allowed;
  - a non-friend sees only the username and Send request;
  - an unknown username returns 404, and `/u/mayachen/` finds `MayaChen`.
- **Privacy form:** it changes only your own setting (404 for others) and is POST-only.
- **Titles in common:** only titles both users completed are counted, and they're hidden when the friend is "Only me."
- **Dashboard Friends card:** it shows watching posters and the in-common count for visible friends, "Activity is private" for "Only me" friends, and pending requests with working buttons.

**Browser verification:**
1. As Maya, with Sam as a friend, open Sam's profile from the dashboard. You see his titles and your titles in common.
2. As Sam, switch privacy to "Only me." Maya's dashboard card and his profile now say his activity is private.
3. Open the profile of a user who isn't your friend by typing `/u/<username>/`. You see only the username and "Send request."
4. On your own profile, switch privacy back.

**Acceptance criteria:**
- [ ] Profiles show exactly what the privacy rules allow, checked through `can_see_activity` only.
- [ ] Titles in common count only titles both users completed.
- [ ] The privacy setting is changeable only by its owner.
- [ ] The dashboard Friends card matches the prototype.
- [ ] All tests pass.

**Git checkpoint:** `Add profile pages, privacy setting, and dashboard friends card`

---

## Phase 8: Personal watch lists

**Workflow:** 4 (Collaborative lists) · **PRD stories:** 47, 48, 52, 54, 55, 58, 59

**Objective:** users can create their own named lists and add titles to them from anywhere. Collaboration comes in Phase 9.

**Features:**
- the `WatchList`, `ListMembership` and `ListItem` models;
- creating, renaming and deleting lists;
- the "+ List" menu;
- removing items, with live counts.

**Tasks:**
1. Create the `lists` app and write its models:
   - `WatchList`: `owner`, `name` (up to 100 characters), `visibility` (default `private`), `created_at`, with `UniqueConstraint("owner", Lower("name"), name="unique_list_name_per_owner_ci")`;
   - `ListMembership`: `role` choices, with a unique (`watchlist`, `user`) rule;
   - `ListItem`: `added_by` uses `SET_NULL` and is nullable, `note` is up to 200 characters and blank, with a unique (`watchlist`, `media_item`) rule;
   - `WatchList.members = ManyToManyField(User, through="ListMembership")`.
2. When a list is created, add an `owner` membership for its creator in the same transaction.
3. Add `can_view_list`, `can_edit_list` and `can_manage_list` to `core/permissions.py`. For now, only the owner passes. Phase 9 extends them.
4. Build the views:
   - the index (your lists, each with its item count);
   - the create form, which shows "You already have a list with that name," checked ignoring capitals;
   - the detail page (items with poster, title, status pill and "added by");
   - the rename form;
   - delete (POST, which returns `HttpResponseClientRedirect` to the index).
5. Build the **"+ List" menu**. A "+ List" button `hx-get`s `lists:add_menu` and receives a fragment listing the lists the user can edit. Each choice `hx-post`s to `lists:add_item` with `media_type` and `tmdb_id`, which:
   - uses `get_or_create_media_item`;
   - creates the `ListItem` with `added_by` set to the user;
   - returns "Added to X (N titles)," or "Already on this list" when the unique rule is hit, caught as `IntegrityError` and also checked beforehand.
6. Add the "+ List" button to search rows, Browse cards, the detail page, My Titles rows and dashboard cards.
7. Write `lists:remove_item` (POST). It removes the row with `hx-swap="delete"` and updates the item count with an out-of-band swap.
8. Turn on the "Lists" sidebar link.

**Files:**
- **Created:** `lists/` (`apps.py`, `models.py`, `views.py`, `urls.py`, `forms.py`, `admin.py`, `tests/`, `migrations/0001_initial.py`), `templates/lists/index.html`, `form.html`, `detail.html`, `add_menu.html`, `templates/core/partials/add_to_list_button.html`.
- **Modified:** `core/permissions.py`, `config/settings.py`, `config/urls.py`, `templates/base.html`, the search, browse, detail and my_titles templates, and `templates/core/dashboard.html`.

**Models and migrations:** `lists 0001`, which creates `WatchList`, `ListMembership` and `ListItem`.

**Dependencies:** Phase 3, for `MediaItem` and `get_or_create_media_item`.

**Automated tests:**
- **Database rules** (each raises `IntegrityError`):
  - a duplicate list name for the same owner, ignoring capitals;
  - a duplicate list item.

  A different owner *can* reuse a name.
- **Create:** creating a list also creates the owner membership, and the form error appears for a duplicate name.
- **Add item:**
  - it creates the item, with `added_by` set;
  - adding a duplicate returns "Already on this list";
  - TMDB down for a new title returns an error fragment.
- **Add menu:** lists only the user's own lists.
- **Remove:** removes the item and returns the out-of-band count.
- **Rename and delete:** owner only. Another user gets 404, because they can't see the list. Delete returns the `HX-Redirect` header.
- **Permissions:** another user can't view, edit or delete someone else's list (404).

**Browser verification:**
1. Create "Horror Month," then try creating "horror month." You see the error.
2. From search, use "+ List" on two titles to add them to Horror Month. The toast shows the count. Try adding one again, and you see "Already on this list."
3. Open the list and remove a title. It disappears and the count drops.
4. Rename the list, then delete it. You're taken back to the Lists page.

**Acceptance criteria:**
- [ ] Lists can be created, renamed and deleted, with names unique per owner ignoring capitals.
- [ ] Titles can be added from search, browse, detail, My Titles and the dashboard, with each title at most once per list.
- [ ] Removing a title updates the page in place, including the count.
- [ ] All tests pass.

**Git checkpoint:** `Add personal watch lists with add-to-list menu`

---

## Phase 9: List collaboration, roles and visibility

**Workflow:** 4 (Collaborative lists) · **PRD stories:** 49, 50, 51, 53, 56, 57, 60, 61

**Objective:** list owners share lists with friends as editors or viewers and control visibility, and everyone sees exactly what their role allows.

**Features:**
- members and roles;
- leaving a list;
- visibility;
- notes;
- "added by," including deleted users;
- read-only viewing;
- hiding lists with 404;
- the dashboard Collaborative lists card;
- visible lists on profiles.

**Tasks:**
1. Extend `core/permissions.py` with the full rules:
   - **`can_view_list`:**
     - any member can view;
     - for `friends` visibility, the owner's friends can view;
     - for `public`, anyone logged in can view;
     - for `private`, only members can view.

     Members keep access even after an unfriend.
   - **`can_edit_list`:** owner or editor.
   - **`can_manage_list`:** owner only.
   - Add a queryset helper, `visible_lists_for(user)`, so detail views filter with it and return 404.
2. Add a members section on the list detail page, shown only to the owner:
   - **Add member:** choose from **your friends** who aren't already members, plus a role. Adding a non-friend through a crafted POST is rejected with 400.
   - **Change role** and **remove member.**
3. Write `lists:leave` (POST, for members other than the owner). The owner sees no Leave button and gets 400 if they post anyway.
4. Write `lists:visibility` (POST, owner only), with a selector for private, friends and public.
5. Add notes. Owners and editors can add or edit a note (up to 200 characters) on each item through `lists:edit_note` (`hx-post`, which swaps the row). Viewers see notes but not the edit controls.
6. Show "added by {username}," or "added by a deleted user" when `added_by` is null.
7. **Viewers get a read-only page:** no remove, note-edit or member controls, and a "You're a viewer (read only)" note. The "+ List" menu excludes lists where the user is only a viewer.
8. Split the Lists index into **My lists** and **Shared with me**, each showing the visibility and role tags.
9. Add the dashboard **Collaborative lists** card (Version A): list cards with visibility and role tags, member avatars and poster thumbnails, which expand in place to show their items through an `hx-get` of the list's items fragment.
10. Show the lists the viewer may see on profile pages (added to Phase 7's profile).

**Files:**
- **Modified:** `core/permissions.py`, `lists/views.py`, `lists/urls.py`, `lists/forms.py`, `templates/lists/*.html`, `templates/accounts/profile.html`, `templates/core/dashboard.html`.
- **Created:** `templates/core/partials/lists_card.html`, `lists/tests/test_permissions.py`, `lists/tests/test_members.py`.

**Models and migrations:** none. The roles, visibility and notes fields already exist from Phase 8.

**Dependencies:** Phases 6 (friends), 7 (profiles) and 8 (lists).

**Automated tests:**
- **The permission matrix**, a table-driven test. For each visibility (private, friends, public) and each viewer type (owner, editor, viewer, the owner's friend who isn't a member, a logged-in non-friend, and an anonymous user), check:
  - view → 200, 404, or a redirect to login for anonymous users;
  - add or remove an item → allowed, 403 or 404;
  - manage members → owner only.
- **Members:**
  - you can add only friends (a non-friend gets 400);
  - adding someone twice raises `IntegrityError` and is reported cleanly;
  - changing a role and removing a member work for the owner only.
- **Leaving:** an editor can leave; the owner gets 400.
- **Unfriend:** a member keeps access after the owner unfriends them.
- **Notes:** an editor can edit one; a viewer posting a note gets 403.
- **Deleted users:** with `added_by` null, the page shows "added by a deleted user."
- **Add menu:** excludes lists where the user is a viewer.
- **Profile:** shows only the lists the viewer may see.

**Browser verification:**

Use three accounts: Maya (owner), Priya (editor) and Sam (viewer).

1. As Maya, add Priya as an editor and Sam as a viewer to "Anime night picks."
2. As Priya, add a title with a note. As Sam, the list is read-only, and it doesn't appear in Sam's "+ List" menu.
3. Change the visibility to Friends. A friend of Maya's who isn't a member can now open the list. A non-friend typing its URL gets "Page not found."
4. As Priya, leave the list. It disappears from her Shared with me section.
5. Check that Maya's dashboard Collaborative lists card expands to show the items.

**Acceptance criteria:**
- [ ] Owners add only friends, and editors and viewers have exactly the documented powers.
- [ ] Lists outside a user's access return 404, and forbidden writes on visible lists return 403.
- [ ] Members can leave; owners can't.
- [ ] Notes and "added by" (including deleted users) display correctly.
- [ ] The dashboard card and profile lists match the prototype and the rules.
- [ ] All tests pass.

**Git checkpoint:** `Add list collaboration, roles, visibility, and notes`

---

## Phase 10: Create watch groups and invite friends

**Workflow:** 5 (Watch groups) · **PRD stories:** 62, 63, 64, 65, 66, 67, 68, 69

**Objective:** users create watch groups, which get a shared list and a single admin, and invite friends, who can accept or decline.

**Features:**
- the `WatchGroup`, `GroupMembership` and `GroupInvite` models;
- the link from a shared list to its group;
- the create form;
- invites with the sharing notice;
- the 20-member limit;
- invite badges.

**Tasks:**
1. Create the `groups` app and write its models:
   - `WatchGroup`: `name` (up to 100 characters), `description` (up to 200), `created_by`, `created_at`, with `UniqueConstraint("created_by", Lower("name"))`;
   - `GroupMembership`: `role` choices, a unique (`group`, `user`) rule and `UniqueConstraint(fields=["group"], condition=Q(role="admin"), name="one_admin_per_group")`;
   - `GroupInvite`: a partial unique rule on (`group`, `invited_user`) where `status="pending"`.
2. Add `group = OneToOneField("groups.WatchGroup", null=True, blank=True, on_delete=CASCADE, related_name="shared_list")` to `lists.WatchList`, with its migration. Exclude group lists (`group__isnull=False`) from the Lists index and the Collaborative lists card.
3. Write the create view (`groups:create`). In one transaction it creates:
   - the group;
   - an admin membership for the creator;
   - a shared `WatchList` (`owner` = the creator, `visibility="private"`, `group` set, and the same name).

   It shows "You already have a group with that name" when needed.
4. Add `is_group_member` and `is_group_admin` to `core/permissions.py`, and extend `can_view_list` and `can_edit_list` so members of a list's group count as editors.
5. Write `groups:invite` (POST, admin only, choosing from the admin's friends). It rejects:
   - non-friends;
   - existing members;
   - people who already have a pending invite ("Invite already pending");
   - a full group, when members plus pending invites reach `GROUP_MAX_MEMBERS` = 20 ("This group is full (20 members)").
6. Write `groups:accept_invite` and `groups:decline_invite`:
   - only the invited user can act; anyone else gets 404;
   - **accept** re-checks the limit, counting members only, then creates a membership with role `member` and sets the invite to accepted;
   - **decline** sets the invite to declined.
7. Build the Groups index (`groups:index`):
   - pending invites at the top, each showing who invited you, the group name, and the notice **"Group members can see your status for titles on the shared list,"** with Join and Decline;
   - then your groups as compact cards. The full group page comes in Phase 11.
8. Add the pending invite count to `nav_counts` for the sidebar Groups badge, and turn on the "Groups" link.

**Files:**
- **Created:** `groups/` (`apps.py`, `models.py`, `views.py`, `urls.py`, `forms.py`, `admin.py`, `tests/`, `migrations/0001_initial.py`), `lists/migrations/0002_watchlist_group.py`, `templates/groups/index.html`, `templates/groups/form.html`.
- **Modified:** `lists/models.py`, `lists/views.py` (exclude group lists), `core/permissions.py`, `core/context_processors.py`, `config/settings.py` (the app and `GROUP_MAX_MEMBERS`), `config/urls.py`, `templates/base.html`.

**Models and migrations:**
- `groups 0001`: `WatchGroup`, `GroupMembership` and `GroupInvite`.
- `lists 0002`: adds `WatchList.group`, which depends on `groups 0001`.

**Dependencies:** Phases 6 (friends) and 8–9 (lists and permissions).

**Automated tests:**
- **Database rules** (each raises `IntegrityError`):
  - a second admin in the same group;
  - a duplicate group name for the same creator, ignoring capitals;
  - a second pending invite to the same person;
  - a duplicate membership.
- **Create:** produces the group, the admin membership and a linked shared list in one transaction. The shared list doesn't appear in the Lists index.
- **Invite:**
  - only the admin can invite (403 for members, 404 for non-members);
  - non-friends get 400;
  - an existing member or a pending duplicate shows its message;
  - **the limit:** with 18 members and 2 pending invites, a new invite is refused; when an invite is accepted at 20 members, it's refused.
- **Accept and decline:** only the invited user can act. Accepting creates a member, and declining marks the invite declined.
- **Notice and badge:** the invite text contains the sharing notice, and the badge count is correct.
- **Shared list:** a group member passes `can_edit_list` for the shared list; a non-member doesn't.

**Browser verification:**
1. As Maya, create "Friday Movie Club." It appears on Groups but not on Lists.
2. Invite Sam. Sam's Groups badge shows 1, and the invite shows the sharing notice. Join as Sam.
3. Try inviting a non-friend by crafting the form (pick from the dropdown, not by typing). It isn't offered, and a direct POST is refused.
4. Optional: temporarily set `GROUP_MAX_MEMBERS = 2` in settings to see "This group is full."

**Acceptance criteria:**
- [ ] Creating a group makes its single admin and its shared list.
- [ ] Only the admin invites, and only friends.
- [ ] The 20-member limit counts pending invites and is re-checked when an invite is accepted.
- [ ] Invites show the sharing notice, and badges update.
- [ ] Shared lists are hidden from the Lists pages.
- [ ] All tests pass.

**Git checkpoint:** `Add watch groups, shared lists, and friend invites`

---

## Phase 11: Group page, member grid and membership management

**Workflow:** 5 (Watch groups) · **PRD stories:** 70, 71, 72, 73, 74, 75, 76

**Objective:** group members coordinate on one page: they edit the shared list, see who has watched what, and manage membership.

**Features:**
- the group detail page;
- shared-list editing;
- the member-by-title grid with the privacy exception;
- the member list;
- leave, remove a member and delete the group;
- the dashboard Groups card.

**Tasks:**
1. Build the group detail page (`groups:detail`), for members only, filtered by queryset so others get 404. It shows:
   - the name, description and member list with roles;
   - the shared list, reusing the list item partials, with add and remove allowed for every member;
   - the "+ List" menu, which now also offers your groups' shared lists, marked with the group name.
2. Build the **member grid** (`groups:grid`, a GET fragment that's also included on the detail page):
   - rows are the shared-list titles and columns are the members, with you first;
   - each cell is a colored dot for that member's `WatchEntry` status, or "not tracked," with a legend;
   - **the privacy exception:** cells are shown for every member regardless of `activity_visibility`, but **only** for titles on this shared list. Nothing else about "Only me" members is revealed. This is a documented exception to `can_see_activity`; give it its own clearly named helper.
   - the grid scrolls sideways when there are many members.
3. Write `groups:leave` (POST). Members can leave; the admin gets 400 and the page shows "Delete group" instead.
4. Write `groups:remove_member` (POST, admin only, and not on yourself).
5. Write `groups:delete` (POST, admin only, with a confirmation). It deletes the group, which deletes the shared list through `CASCADE`, along with the memberships and invites, then returns `HttpResponseClientRedirect` to the Groups index.
6. Add the dashboard **Watch groups** card (Version A):
   - pending invites at the top;
   - compact cards with the name, role tag, member avatars and a line such as "Now: X — 3 of 5 watching" (the most-watched shared title);
   - clicking a card expands its grid in place (`hx-get` `groups:grid`).

**Files:**
- **Created:** `templates/groups/detail.html`, `templates/groups/partials/grid.html`, `templates/core/partials/groups_card.html`, `groups/tests/test_detail.py`, `groups/tests/test_grid.py`, `groups/tests/test_membership.py`.
- **Modified:** `groups/views.py`, `groups/urls.py`, `core/permissions.py`, `lists/views.py` (the add menu includes group lists), `templates/lists/add_menu.html`, `templates/core/dashboard.html`, `static/css/watchparty.css` (grid).

**Models and migrations:** none.

**Dependencies:** Phases 4 (statuses), 7 (privacy) and 10 (groups).

**Automated tests:**
- **Access:** non-members get 404 on the detail page, the grid and every action.
- **Shared list:**
  - any member can add and remove items, and a non-member can't;
  - group lists appear in members' "+ List" menu.
- **Grid:**
  - it shows the right status dot per member and title, and reflects a member's own status change;
  - **an "Only me" member's statuses for shared-list titles appear in the grid, while their profile still shows "Activity is private"** and their other titles appear nowhere.
- **Membership:**
  - a member can leave; the admin's leave returns 400;
  - the admin can remove a member, a member can't remove anyone (403), and the admin can't remove themselves.
- **Delete:**
  - it removes the group, its shared list, its memberships and its invites, and returns the `HX-Redirect` header;
  - only the admin can do it.
- **Dashboard card:** the "Now: …" headline is computed correctly, and the expanded grid fragment renders.

**Browser verification:**
1. As Maya (admin of Friday Movie Club, with Sam and Priya as members), add three titles to the shared list.
2. As Sam, set one of them to Watching. Maya's grid shows Sam's blue dot.
3. As Priya, set privacy to "Only me." Priya's dots still show in the group grid, but her profile says her activity is private.
4. As Sam, leave the group. As Maya, look for a Leave button. There isn't one, only "Delete group."
5. Expand the group card on the dashboard. Then, as Maya, delete the group. You're redirected, and the shared list is gone.

**Acceptance criteria:**
- [ ] Members can edit the shared list and see the grid, and non-members can't see the group at all.
- [ ] The grid applies the privacy exception to shared-list titles only.
- [ ] Members can leave, and the admin can only delete.
- [ ] Deleting a group removes its shared list, memberships and invites.
- [ ] The dashboard Groups card expands to the grid.
- [ ] All tests pass.

**Git checkpoint:** `Add group page, member grid, and membership management`

---

## Phase 12: Finishing, user-deletion rules and full verification

**Workflow:** all five · **PRD stories:** 77, plus the deletion rules and a check of every story

**Objective:** the app meets every PRD requirement, is fully tested, and is ready to demonstrate.

**Features:**
- the official TMDB logo;
- the finished About page;
- verified rules for when an admin deletes a user;
- coverage review;
- a full walkthrough of every story.

**Tasks:**
1. Download an official TMDB logo SVG by hand from themoviedb.org/about/logos-attribution into `static/img/`. Replace the footer placeholder with it, keeping it smaller than the Watchparty brand, and put it on the About page too.
2. Write an integration test for deleting a user. Create a user who:
   - has tracked titles and friendships in both directions;
   - owns a list with members;
   - is an editor on another list and added items to it;
   - admins a group with members and a pending invite;
   - is a member of another group.

   Delete them with `User.delete()`, which is what the admin site does, and check that:
   - their entries, friendships, memberships, invites, owned lists and administered groups (with their shared lists) are gone;
   - the items they added to the other list remain, with `added_by` set to null and shown as "added by a deleted user."
3. Run `coverage run --branch --source=. manage.py test` and `coverage report -m`. Add tests wherever `core/permissions.py`, `catalog/tmdb.py`, `tracking/services.py` or any view has uncovered branches.
4. Do a full walkthrough of the user stories, 1–77, using the checklist below. Fix anything that fails, and add a test for each fix.
5. Remove any leftover dimmed navigation items, debugging output and unused templates. Confirm that `DEBUG`-only settings aren't relied on.

**Files:**
- **Created:** `static/img/tmdb-logo.svg` (the official file), `core/tests/test_user_deletion.py`.
- **Modified:** `templates/base.html`, `templates/core/about.html`, and any files needing fixes found by the walkthrough.

**Models and migrations:** none expected. If the walkthrough finds a model bug, fix it with a new migration, never by editing an applied one.

**Dependencies:** Phases 0–11.

**Automated tests:**
- the user-deletion test above;
- any gap-filling tests found by coverage;
- the full suite passes with **no network access**.

**Browser verification, the end-to-end checklist:**

Use three test accounts. Tick each item as you check it.

1. **Accounts:**
   - sign up;
   - log in with different capitals;
   - log out;
   - pages redirect to login when logged out;
   - an admin can reset a password.
2. **Watched lists:**
   - search (dropdown, then Enter for the full page);
   - Browse, including Anime;
   - the detail page;
   - set every status;
   - rating rules;
   - Recently completed order;
   - the dashboard cards;
   - TMDB outage behavior (with an invalid token).
3. **Friends:**
   - send, accept, decline and cross requests;
   - unfriend (memberships remain);
   - profiles for a friend, a private friend and a non-friend;
   - titles in common.
4. **Collaborative lists:**
   - create and rename lists, with a duplicate name refused;
   - add and remove titles;
   - editor and viewer powers;
   - visibility from each viewer's point of view;
   - leave a list;
   - notes, and "added by a deleted user" (delete a test user in the admin).
5. **Watch groups:**
   - create a group;
   - invite only friends, with the notice;
   - the limit;
   - edit the shared list;
   - the grid, including an "Only me" member;
   - leave, remove a member and delete the group;
   - the dashboard card.
6. **Credit:** the TMDB logo and exact notice appear in the footer and on About.

**Acceptance criteria:**
- [ ] Every one of the 77 PRD user stories has been checked in the browser.
- [ ] The rules for deleting a user behave exactly as the PRD specifies.
- [ ] The official TMDB logo and notice are shown.
- [ ] The full test suite passes offline, and the coverage report has been reviewed, with no untested branches in permissions, the TMDB client or services.
- [ ] The repository contains no TMDB token or other secret.

**Git checkpoint:** `Add TMDB attribution, user deletion tests, and final verification`

---

## Phase summary

| Phase | Delivers | Workflow | Key models and migrations | Depends on |
|---|---|---|---|---|
| 0 | Project, custom user model, layout | Accounts | `accounts 0001` (User) | none |
| 1 | Sign up, login, logout | Accounts | none | 0 |
| 2 | TMDB client and search | Watched lists | none | 1 |
| 3 | Track titles, My Titles | Watched lists | `catalog 0001` (MediaItem), `tracking 0001` (WatchEntry) | 2 |
| 4 | Ratings, `completed_at`, **MVP dashboard** | Watched lists | `tracking 0002` | 3 |
| 5 | Detail page, outage fallbacks, Browse/Anime | Watched lists | none | 2–4 |
| 6 | Friend requests | Friends | `friends 0001` (FriendRequest) | 1 |
| 7 | Profiles, privacy, dashboard friends | Accounts, Friends | none | 4, 6 |
| 8 | Personal lists, "+ List" menu | Collaborative lists | `lists 0001` (WatchList, ListMembership, ListItem) | 3 |
| 9 | Members, roles, visibility, notes | Collaborative lists | none | 6, 7, 8 |
| 10 | Groups, shared list, invites, limit | Watch groups | `groups 0001`, `lists 0002` (WatchList.group) | 6, 8, 9 |
| 11 | Group page, grid, membership management | Watch groups | none | 4, 7, 10 |
| 12 | Logo, user-deletion tests, full verification | All | none expected | 0–11 |
