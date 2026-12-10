# Technical Research: Entertainment Tracking & Social Web App

**Date:** 2026-12-10 (reviewed and finalized the same day)
**Status:** Complete. Every question below has sources, findings and a final decision. No open item blocks implementation.

Every claim below is cited to a page fetched on the date above. Pages that could not be fetched are marked. Secondary sources are labeled **(secondary)**.

## Final technology stack

| Layer | Decision |
|-------|----------|
| Language | Python 3.14 (installed locally: 3.14.7). Django 6.1 supports Python 3.12–3.15. [Django install FAQ] |
| Framework | Django 6.1 (installed locally: 6.1). Pin `Django>=6.1,<6.2`. |
| Database | SQLite, in development and for the project submission. The local SQLite is 3.50.4; Django 6.1 needs 3.37.0 or later. [Django databases] |
| Frontend | Django templates + htmx 2.x, served by django-htmx's `{% htmx_script %}`. No JavaScript framework, no CSS framework required. |
| Entertainment data | TMDB API v3 only (movies, TV and anime). No second API. |
| HTTP client | `httpx` |
| Cache | Django's default `LocMemCache` |
| Testing | Django `TestCase` + test client + `unittest.mock`, measured with coverage.py |
| Third-party Python packages | Exactly three: `django-htmx`, `httpx`, `coverage` |
| Use | Non-commercial student project, so TMDB's free non-commercial license applies (confirmed by the project owner). |

Sources for this table: Django FAQ, Installation: https://docs.djangoproject.com/en/6.1/faq/install/ ("6.1 | 3.12, 3.13, 3.14, 3.15 (added in 6.1.3)"); Django databases reference: https://docs.djangoproject.com/en/6.1/ref/databases/ ("Django supports SQLite 3.37.0 and later."). Local versions were read from the project's virtual environment on 2026-12-10.

**Versions checked on 2026-12-10:**

- **Django:** The current release series is 6.1. The release-notes index lists 6.1.5, but the download page still shows 6.1.4. The LTS release is 5.2.
- **htmx:** django-htmx 1.29.0 vendors htmx **2.0.10** as its default and htmx 4.0.0-beta6 as an opt-in (`version=4`). Its changelog says "The default htmx version remains 2, since htmx 4 is in beta." [django-htmx changelog: https://django-htmx.readthedocs.io/en/latest/changelog.html]
- **Other packages:** django-htmx 1.29.0, coverage.py 7.18.0.

## Summary of decisions

| # | Question | Decision |
|---|----------|----------|
| 1 | Anime data source | Use **TMDB only**. Anime is in TMDB as normal TV/movie entries, filtered with genre 16 (Animation) + origin country JP. No anime-specific API. |
| 2 | Model structure | Use a **custom `User` (AbstractUser)** from day one. Add a local **`MediaItem` table** keyed by `(media_type, tmdb_id)` and refreshed after 30 days. Use explicit `through` models for memberships, and add `UniqueConstraint`/`CheckConstraint` in `Meta`. SQLite database. |
| 3 | Auth | Use `django.contrib.auth` with the built-in `LoginView`/`LogoutView` (logout is POST-only) and a sign-up form that subclasses `UserCreationForm`. Turn on `LoginRequiredMiddleware` and mark public views with `@login_not_required`. Do object-level checks in a `permissions.py` module. Send the CSRF token through `hx-headers` on `<body>`. |
| 4 | Friendships | Use one **`FriendRequest` model** (`pending`/`accepted`), one row per pair. The database blocks self-friending and duplicates **in either direction** (verified on SQLite). Declining or unfriending deletes the row. |
| 5 | Collaborative lists | Use a `WatchList` (owner + visibility) plus a **`ListMembership` through model with a role** (owner/editor/viewer). Write a small permission helper module. No permissions library. |
| 6 | Watch groups | Name the model **`WatchGroup`**, not `Group`. Add a `GroupMembership` through model with a role, a `GroupInvite` model (friends only), and a shared `WatchList`. Group progress is read from members' own `WatchEntry` rows. |
| 7 | TMDB communication | Call **API v3** from the server only, using the **Read Access Token as a Bearer header** read from the `TMDB_TOKEN` environment variable. Use **`httpx`**, cache results with Django's cache framework, build image URLs from `/configuration`, and show the TMDB logo and notice. |
| 8 | HTMX usage | Use django-htmx's `request.htmx` to return partial templates (Django 6.0+ `{% partialdef %}`). Build active search with `hx-trigger="input changed delay:500ms, keyup[key=='Enter']"`. Use `hx-post` + `hx-target`/`hx-swap` for list edits, OOB swaps for counters, and `hx-push-url` only on URLs that can also render a full page. htmx 2.x. |
| 9 | Testing | Use **Django `TestCase` + test client**. Mock the TMDB client module with `unittest.mock.patch`. Test HTMX partials by sending `headers={"HX-Request": "true"}`. Add permission tests per role and constraint tests, and run `coverage run --branch`. |

---

## 1. Anime data: TMDB alone or another API?

**Research question:** Does TMDB cover anime well enough, or should the app integrate a dedicated anime API (AniList, Jikan/MyAnimeList, Kitsu)?

**Sources:**
- TMDB, Discover TV reference: https://developer.themoviedb.org/reference/discover-tv
- TMDB, TV genre list reference: https://developer.themoviedb.org/reference/genre-tv-list
- TMDB, Keyword "anime" (ID 210024): https://www.themoviedb.org/keyword/210024
- TMDB, TV season details reference: https://developer.themoviedb.org/reference/tv-season-details
- TMDB, TV episode groups reference: https://developer.themoviedb.org/reference/tv-series-episode-groups
- TMDB, One Piece seasons page: https://www.themoviedb.org/tv/37854-one-piece/seasons
- TMDB, One Piece episode groups page: https://www.themoviedb.org/tv/37854-one-piece/episode_groups
- AniList API docs (official GitBook): https://anilist.gitbook.io/anilist-apiv2-docs/docs/guide/rate-limiting, https://anilist.gitbook.io/anilist-apiv2-docs/docs/guide/terms-of-use, https://anilist.gitbook.io/anilist-apiv2-docs/docs/guide/introduction
- AniList docs site https://docs.anilist.co/guide/rate-limiting and https://docs.anilist.co/guide/terms-of-use: **could not fetch (HTTP 403)**. The GitBook pages above were used instead.
- Jikan REST repository README: https://github.com/jikan-me/jikan-rest
- Jikan docs https://docs.api.jikan.moe/ and https://jikan.moe/: **fetched but returned no readable content** (JavaScript-rendered). The rate-limit figure below comes from a search-result snippet of docs.api.jikan.moe and is not a direct read.
- Kitsu docs https://kitsu.docs.apiary.io/ and https://hummingbird-me.github.io/api-docs: **fetched but returned no readable content.** Rate-limit information on Kitsu came only from **(secondary)** search results.

**Important findings:**
- TMDB's `/3/discover/tv` supports `with_genres`, `with_keywords`, `with_origin_country` and `with_original_language`. `with_genres` and `with_keywords` take comma (AND) or pipe (OR) lists. [TMDB Discover TV]
- Genre ID `16` is "Animation" in the TV genre list. [TMDB TV genre list]
- An anime filter is therefore possible: `with_genres=16&with_origin_country=JP`, or `with_keywords=210024`. [TMDB Discover TV; TMDB TV genre list; TMDB keyword page]
- TMDB has a keyword "anime" (ID 210024) attached to 2,562 movies. The page did not show a TV count. [TMDB keyword page]
- Seasons and episodes are available from `/3/tv/{series_id}/season/{season_number}`. Each episode has `episode_number`, `season_number`, `air_date`, `runtime`, `name`, `overview` and `still_path`. [TMDB season details]
- Long-running anime are split into seasons. For example, One Piece has 23 numbered seasons plus Specials, such as Season 21 "Wano Country Arc" with 197 episodes. [TMDB One Piece seasons]
- TMDB also supports alternative orderings through "episode groups" (`/3/tv/{series_id}/episode_groups`). [TMDB episode groups reference]
- One Piece has 17 episode groups, including "Absolute" and Crunchyroll/Netflix orderings. This matters because anime fans often count episodes absolutely. [TMDB One Piece episode groups]
- **AniList:** The API is free and public. [AniList introduction] The normal rate limit is 90 requests per minute, but the page says it is "currently in a degraded state and is limited to 30 requests per minute." Going over the limit causes a 1-minute timeout with HTTP 429. [AniList rate limiting]
- **AniList terms:** Use is free under $150 of revenue per month. "Hoarding or mass collection of data… is strictly prohibited," as is using the API as data storage. [AniList terms]
- **Jikan:** It is unofficial and "scrapes the website" of MyAnimeList. It "does not support authenticated requests" and asks users to respect MyAnimeList's Terms of Service. [Jikan README]
- **Jikan rate limits:** 60 requests per minute and 3 per second. You can also be rate-limited by MyAnimeList itself. This is from a search snippet of the official docs, not a direct read. [docs.api.jikan.moe via search]
- **Kitsu:** No readable primary documentation could be fetched. **(secondary)** reports say no hard rate limit is published and the docs are being migrated from Apiary to OpenAPI.

- `/3/discover/movie` also accepts `with_origin_country` (a string parameter), so the same filter works for anime films. [TMDB Discover Movie: https://developer.themoviedb.org/reference/discover-movie]

**Recommended decision (final, confirmed by the project owner):** Use **TMDB as the only data source**. Treat anime as ordinary TMDB `tv`/`movie` items, and provide an "Anime" browse filter using `/3/discover/tv` and `/3/discover/movie` with `with_genres=16&with_origin_country=JP`. Use TMDB's default season numbering and ignore episode groups. Do not integrate AniList, Jikan or Kitsu.

**Reason for the decision:** A second API would add a second ID space, a mapping problem (TMDB ID ↔ AniList ID), stricter rate limits (30–90/min versus about 40/sec on TMDB) and extra terms to follow. TMDB already has the shows, seasons, episodes and images the app needs. Jikan depends on scraping and Kitsu's documentation could not be confirmed, so both are risky for a graded project.

---

## 2. Django database model structure

**Research question:** How should the Django models be structured? This covers the user model, whether to cache TMDB data locally or store only IDs, relationship fields, constraints and indexes.

**Sources:**
- Django 6.1, Customizing authentication: https://docs.djangoproject.com/en/stable/topics/auth/customizing/
- Django 6.1, Models (extra fields on many-to-many): https://docs.djangoproject.com/en/stable/topics/db/models/
- Django 6.1, Constraints reference: https://docs.djangoproject.com/en/stable/ref/models/constraints/
- Django 6.1, Model Meta options: https://docs.djangoproject.com/en/stable/ref/models/options/
- Django 6.1, Model field reference: https://docs.djangoproject.com/en/stable/ref/models/fields/
- Django 5.1 release notes: https://docs.djangoproject.com/en/6.1/releases/5.1/
- Django 6.0 release notes: https://docs.djangoproject.com/en/6.1/releases/6.0/
- TMDB API Terms of Use: https://www.themoviedb.org/api-terms-of-use

**Important findings:**
- Django recommends that a new project subclass `AbstractUser` (`class User(AbstractUser): pass`) and set `AUTH_USER_MODEL` "before creating any migrations or running manage.py migrate for the first time." [Customizing auth]
- Changing `AUTH_USER_MODEL` later "requires manually fixing your schema, moving your data… and possibly manually reapplying some migrations." [Customizing auth]
- Refer to the user model as `settings.AUTH_USER_MODEL` in foreign keys and use `get_user_model()` at runtime. [Customizing auth]
- `ManyToManyField(..., through="Membership")` lets you put extra fields on the relationship. [Models]
- On a custom through model, Django recommends a `UniqueConstraint` on the two foreign keys to prevent duplicate pairs. [Models]
- `add()`/`create()`/`set()` work on through relations if you pass `through_defaults`. [Models]
- `UniqueConstraint(fields=[...], name=...)` requires a `name`. It also supports `condition=Q(...)` (partial unique) and expressions. [Constraints]
- `CheckConstraint(condition=Q(...), name=...)` is the current signature. [Constraints] The old `check=` keyword was deprecated in 5.1 [5.1 notes] and **removed in 6.0** [6.0 notes]. Older tutorials that use `check=` will fail on Django 6.x.
- "A database index is automatically created on the ForeignKey." [Fields] Extra composite indexes go in `Meta.indexes`. [Meta options]
- The TMDB terms forbid caching "for longer than 6 months, any information obtained through or from TMDB." [TMDB Terms]

**Recommended decision:**
- Create an `accounts` app with `User(AbstractUser)` as its first migration.
- Use SQLite (Django's default `django.db.backends.sqlite3`) for the whole project. No database server is needed.
- Add a **`MediaItem`** table holding `media_type` ("movie"/"tv"), `tmdb_id`, `title`, `poster_path`, `release_date` and `last_fetched_at`. Put `UniqueConstraint(fields=["media_type","tmdb_id"])` on it.
  - Store only a small display subset. Create the row with `get_or_create` the first time a user saves a title, and refresh it from TMDB when `last_fetched_at` is older than **30 days**, well under the 6-month limit.
  - All user data points to `MediaItem` through a ForeignKey. Do not store bare TMDB IDs scattered across tables.
- Core tables:
  - `WatchEntry`: user, media_item, status (`planned`/`watching`/`completed`/`dropped`), rating, updated_at. Add `UniqueConstraint(user, media_item)` and `CheckConstraint` rating 1–10 or null.
  - Episode-by-episode tracking is **out of scope**. Status on `WatchEntry` is the unit of progress.
  - `FriendRequest` (see Q4).
  - `WatchList` + `ListMembership` + `ListItem` (see Q5).
  - `WatchGroup` + `GroupMembership` + `GroupInvite` (see Q6).
- Use `TextChoices` for status/role fields. Add `Meta.indexes` only for clear query patterns, for example `Index(fields=["user","status"])` on `WatchEntry`.

**Reason for the decision:**
- A custom user model is effectively free at the start and very expensive to add later.
- A thin local `MediaItem` cache keeps list pages fast, with no TMDB call per row. It enables joins such as "friends who watched X" and keeps the TMDB-dependent fields in one place. Refreshing on age keeps it inside the 6-month cache rule.
- Database constraints enforce the integrity rules even if a view forgets to.

---

## 3. Authentication and authorization

**Research question:** How should login, logout, access control, object-level permissions and CSRF (including with HTMX) be implemented?

**Sources:**
- Django 6.1, Using the authentication system: https://docs.djangoproject.com/en/stable/topics/auth/default/
- Django 6.1, auth reference (ModelBackend): https://docs.djangoproject.com/en/stable/ref/contrib/auth/
- Django 6.1, Middleware reference: https://docs.djangoproject.com/en/stable/ref/middleware/
- Django 5.1 release notes: https://docs.djangoproject.com/en/6.1/releases/5.1/
- Django 5.0 release notes: https://docs.djangoproject.com/en/6.1/releases/5.0/
- Django 6.1, How to use CSRF protection: https://docs.djangoproject.com/en/stable/howto/csrf/
- htmx docs: https://htmx.org/docs/
- django-htmx tips: https://django-htmx.readthedocs.io/en/latest/tips.html

**Important findings:**
- `LogoutView` "Logs a user out on POST requests." [Auth default] GET logout was removed in Django 5.0. [5.0 notes] The logout link must be a small form or an `hx-post` button.
- `login_required` redirects to `settings.LOGIN_URL?next=...`. [Auth default]
- `LoginRequiredMixin` must be leftmost in the base-class list. [Auth default]
- `UserPassesTestMixin.test_func()` handles custom checks, but multiple `UserPassesTestMixin` subclasses cannot be stacked. [Auth default]
- `LoginRequiredMiddleware` was added in Django 5.1. It "redirects all unauthenticated requests to a login page." Views opt out with `@login_not_required`. [5.1 notes; Middleware ref]
- The middleware goes after `AuthenticationMiddleware`, and the login view must be public to avoid redirect loops. [Middleware ref]
- The default `ModelBackend` "does not implement" object permissions. It returns an empty set when `obj` is passed. [auth ref]
- Django's CSRF docs recommend sending the token in an `X-CSRFToken` header for JavaScript requests. [CSRF how-to]
- htmx says `hx-headers` can carry the token and suggests placing it on `<body>`/`<html>`. [htmx docs]
- django-htmx recommends `<body hx-headers='{"x-csrftoken": "{{ csrf_token }}"}'>`, using the variable and not the `{% csrf_token %}` tag. [django-htmx tips]
- `UserCreationForm` and `UserChangeForm` "are tied to User and need to be rewritten or extended to work with a custom user model." For an `AbstractUser` subclass, the docs show subclassing the form with `class Meta(UserCreationForm.Meta): model = CustomUser`. [Customizing auth: https://docs.djangoproject.com/en/6.1/topics/auth/customizing/]

**Recommended decision:**
- Use `django.contrib.auth` with the built-in `LoginView`/`LogoutView` and a sign-up view using `SignUpForm(UserCreationForm)` with `class Meta(UserCreationForm.Meta): model = User`. Register `User` in the admin with `UserAdmin`.
- The logout control is a small `<form method="post">` in the navigation bar.
- Add `LoginRequiredMiddleware` and mark the home, login, signup and about pages with `@login_not_required`.
- Do authorization in plain Python: helpers such as `can_edit_list(user, lst)` in a `permissions.py` module. Call them in each view and return 404 or 403 when they fail.
- Put CSRF in `hx-headers` on `<body>` and keep `CsrfViewMiddleware` on.
- Skip Django's model-level `Permission` system except for admin/staff.

**Reason for the decision:** The middleware makes "logged in by default" the safe default, so a forgotten decorator cannot expose a page. The app's rules ("is this user a member/editor of this list?") depend on relationships, not global permissions. The default backend cannot express them anyway, so explicit helper functions are the simplest correct option.

---

## 4. Friendships and friend requests

**Research question:** How should friend requests and friendships be stored? Should it be one model or two, and one row per pair or two? Which constraints prevent self-friendship and duplicates?

**Sources:**
- Django 6.1, Constraints reference: https://docs.djangoproject.com/en/stable/ref/models/constraints/
- Django 6.1, Models (through / UniqueConstraint guidance): https://docs.djangoproject.com/en/stable/topics/db/models/
- Django 6.1, Model field reference: https://docs.djangoproject.com/en/stable/ref/models/fields/

**Important findings:**
- `CheckConstraint(condition=Q(...) , name=...)` enforces a row-level rule in the database. Combined with `F()`, it can express `~Q(from_user=F("to_user"))`. [Constraints] (`F` in a Q condition is standard ORM usage; the docs example uses a plain value.)
- `UniqueConstraint(fields=[...])` prevents duplicate pairs. [Constraints]
- `condition=` makes a unique constraint partial, for example only for `status="pending"`. [Constraints]
- Expression-based `UniqueConstraint`s are supported. "Functional unique constraints have the same database restrictions as Index.expressions." [Constraints] The `Index.expressions` restrictions name Oracle, PostgreSQL and MariaDB, and none apply to SQLite. [Django indexes: https://docs.djangoproject.com/en/6.1/ref/models/indexes/]
- `Least` and `Greatest` exist in `django.db.models.functions`. On SQLite, "If any expression is `null`, `Least` will return `null`." [Django database functions: https://docs.djangoproject.com/en/6.1/ref/models/database-functions/] This doesn't matter here because both user FKs are required.
- **Verified locally (Django 6.1, SQLite 3.50.4, 2026-12-10):** a throwaway in-memory test model with `UniqueConstraint(Least("a","b"), Greatest("a","b"))` plus `CheckConstraint(condition=~Q(a=F("b")))` accepted 1→2, then rejected 2→1 and a second 1→2 with `UNIQUE constraint failed`, and rejected 3→3 with `CHECK constraint failed`. No project code was written.
- For a self-referential many-to-many through model, "two foreign keys to the same model are permitted, but they will be treated as the two (different) sides." [Models]

**Recommended decision:**
- Use a single model: `FriendRequest(from_user FK→User, to_user FK→User, status: pending/accepted, created_at)`.
- Constraints:
  - `CheckConstraint(condition=~Q(from_user=F("to_user")), name="no_self_friend")`
  - `UniqueConstraint(Least("from_user","to_user"), Greatest("from_user","to_user"), name="unique_friend_pair")`, which blocks duplicates in both directions at the database level.
- In the "send request" view, first check for a reverse pending row (B→A). If it exists, accept it instead of trying to create A→B. If the pair is already accepted, report "already friends."
- **Declining a request or unfriending deletes the row**, so the pair can send a new request later. There is no `declined` status.
- Get friends with `Q(from_user=u) | Q(to_user=u), status="accepted"`, wrapped in a `friends_of(user)` helper.

**Reason for the decision:**
- One row per relationship means there is no pair of symmetric rows to keep in sync, so accept, decline and unfriend each touch a single row.
- Both integrity rules are enforced by the database, and the order-independent constraint was tested on the project's actual Django and SQLite versions.
- Deleting on decline keeps the unique constraint from permanently blocking a pair, without needing extra history tables.

---

## 5. Collaborative lists and permissions

**Research question:** How should shared watch lists with different user roles work, and is a permissions library needed?

**Sources:**
- Django 6.1, Models (extra fields on many-to-many): https://docs.djangoproject.com/en/stable/topics/db/models/
- Django 6.1, auth reference (ModelBackend): https://docs.djangoproject.com/en/stable/ref/contrib/auth/
- Django 6.1, Using the authentication system: https://docs.djangoproject.com/en/stable/topics/auth/default/
- django-guardian docs: https://django-guardian.readthedocs.io/en/stable/
- django-rules (GitHub README): https://github.com/dfunckt/django-rules

**Important findings:**
- A `through` model is Django's documented way to store extra data, such as a role, on a many-to-many link. [Models]
- Django's built-in backend has no object-level permissions. [auth ref]
- `UserPassesTestMixin` can host a custom per-object check. [Auth default]
- **django-guardian** is "an implementation of object permissions for Django providing an extra authentication backend." It stores per-object permissions and supports Django 4.2+. [guardian docs]
- **django-rules** provides predicates ("functions that return True or False") and an `ObjectPermissionBackend`, so `user.has_perm("app.edit_list", obj)` works without extra database tables. [django-rules README]

**Recommended decision:**
- Models:
  - `WatchList(owner FK→User, name, visibility: private/friends/public, created_at)`
  - `ListMembership(watchlist, user, role: owner/editor/viewer)` with `UniqueConstraint(watchlist, user)`
  - `ListItem(watchlist, media_item, added_by, added_at, note)` with `UniqueConstraint(watchlist, media_item)`
  - `WatchList.members = ManyToManyField(User, through="ListMembership")`
- Write one `permissions.py` containing `can_view_list`, `can_edit_list` and `can_manage_list`:
  - Owner or editor can add and remove items.
  - Only the owner can invite, change roles or delete.
  - Viewers and friends can see the list according to `visibility`.
- Call these helpers in every list view and filter querysets by them, so lists the user can't see return 404.
- **Do not add django-guardian or django-rules.**

**Reason for the decision:** The roles already live in `ListMembership`, so permissions follow from existing data. Guardian would duplicate that state in a second set of permission tables that must stay in sync. django-rules is light but only wraps the same predicates. Plain functions are easier to read, test and explain in a project report.

---

## 6. Watch groups and group membership

**Research question:** How should watch groups, membership, invitations and shared progress be modeled?

**Sources:**
- Django 6.1, Models (Group/Membership through example): https://docs.djangoproject.com/en/stable/topics/db/models/
- Django 6.1, Constraints reference: https://docs.djangoproject.com/en/stable/ref/models/constraints/
- Django 6.1, Using the authentication system (auth `Group`/permissions): https://docs.djangoproject.com/en/stable/topics/auth/default/

**Important findings:**
- Django's own docs illustrate `through` with `Group`/`Membership` models holding `date_joined` and `invite_reason`, plus a `UniqueConstraint(person, group)`. [Models] This is the pattern needed here.
- `django.contrib.auth` already has a `Group` model used for permission groups. [Auth default] Reusing the name `Group` for a social feature invites import confusion (`auth.Group` versus `groups.Group`).
- `UniqueConstraint(..., condition=Q(status="pending"))` can allow only one pending invite per user per group while still keeping history rows. [Constraints]

**Recommended decision:**
- Models:
  - `WatchGroup(name, description, created_by, shared_list OneToOneField→WatchList, created_at)`. The shared list is created together with the group.
  - `GroupMembership(group, user, role: admin/member, joined_at)` with `UniqueConstraint(group, user)`
  - `GroupInvite(group, invited_user, invited_by, status: pending/accepted/declined, created_at)` with a partial unique constraint on `(group, invited_user)` where `status="pending"`
  - `WatchGroup.members = ManyToManyField(User, through="GroupMembership")`
- Group members can view and edit the group's shared list: group membership grants editor access in `can_edit_list`.
- Shared progress: the group page shows each member's `WatchEntry` status (planned/watching/completed/dropped) for each item on the shared list, read with a query. There is no separate group progress table.
- Admins can invite **only their friends**, checked with `friends_of()` from Q4. Accepting an invite creates a `GroupMembership` with role `member`.

**Reason for the decision:**
- The name `WatchGroup` avoids clashing with `auth.Group`.
- The membership-through-model pattern comes straight from Django's docs.
- Reusing the per-user progress rows keeps a single source of truth, so watching an episode updates both personal and group views.

---

## 7. Communicating with TMDB

**Research question:** Which API version and auth method should be used? How should keys be handled, HTTP calls made, rate limits respected, responses cached, image URLs built and TMDB attributed?

**Sources:**
- TMDB, Application authentication: https://developer.themoviedb.org/docs/authentication-application
- TMDB, Rate limiting: https://developer.themoviedb.org/docs/rate-limiting
- TMDB, Image basics: https://developer.themoviedb.org/docs/image-basics
- TMDB, Configuration details reference: https://developer.themoviedb.org/reference/configuration-details
- TMDB, Search multi reference: https://developer.themoviedb.org/reference/search-multi
- TMDB, append_to_response: https://developer.themoviedb.org/docs/append-to-response
- TMDB, FAQ: https://developer.themoviedb.org/docs/faq
- TMDB, API Terms of Use: https://www.themoviedb.org/api-terms-of-use
- TMDB, Logos & attribution: https://www.themoviedb.org/about/logos-attribution
- HTTPX, Timeouts: https://www.python-httpx.org/advanced/timeouts/
- Requests, Advanced usage (Sessions, Timeouts, Retries): https://requests.readthedocs.io/en/latest/user/advanced/
- Django 6.1, Cache framework: https://docs.djangoproject.com/en/stable/topics/cache/

**Important findings:**
- **Auth:** v3 accepts either an `api_key` query parameter or the "API Read Access Token" sent as `Authorization: Bearer <token>`. The bearer token works for both v3 and v4, and "Both authentication methods provide the same level of access." [TMDB auth]
- **Rate limits:** The old limit of 40 requests per 10 seconds was disabled in December 2019. Limits now "sit somewhere in the 40 requests per second range" and may change, so clients should respect HTTP 429. [TMDB rate limiting]
- **Useful endpoints:**
  - `/3/search/multi` (params `query`, `include_adult`, `language`, `page`) returns mixed results with `media_type` "movie"/"tv". [TMDB search multi]
  - `append_to_response` merges related sub-requests into one call on movie, TV, season, episode and person details. [TMDB append_to_response] The season-details reference says it takes up to 20 items. [TMDB season details, see Q1]
- **Images:**
  - Image URL = `base_url` + `file_size` + `file_path`, e.g. `https://image.tmdb.org/t/p/w500/<poster_path>`. [TMDB image basics]
  - `/3/configuration` returns `secure_base_url` and valid size lists such as `poster_sizes` (`w92` … `w780`, `original`). [TMDB configuration]
- **Terms:**
  - The base license "does not permit any commercial use." [TMDB Terms] The FAQ says use is free for non-commercial purposes with attribution. [TMDB FAQ]
  - Apps "must use the TMDB logo," less prominent than the app's own branding. [TMDB Terms]
  - The required notice text, quoted from the Terms page: "[App] uses TMDB and the TMDB APIs but is not endorsed, certified, or otherwise approved by TMDB." [TMDB Terms]
  - The FAQ gives a shorter version, "This product uses the TMDB API but is not endorsed or certified by TMDB," placed in an About/Credits section. [TMDB FAQ]
  - Caching longer than 6 months is prohibited. [TMDB Terms]
  - Approved logos are SVG variants on the logos page. [TMDB logos]
- **Key confidentiality:** The Terms page has no explicit key-secrecy clause. [TMDB Terms] Keeping the token server-side is still standard practice, because a key embedded in browser JavaScript is visible to anyone (general practice, not a TMDB quote).
- **HTTP clients:**
  - HTTPX times out by default after 5 seconds of network inactivity. [HTTPX timeouts]
  - Requests does **not** time out unless a timeout is set ("your code may hang for minutes or more"). [Requests advanced]
  - Requests `Session` reuses connections, and retries can be configured with `urllib3.util.Retry`. [Requests advanced]
- **Caching:**
  - Use the Django low-level cache API: `cache.get`, `cache.set(key, value, timeout)` and `cache.get_or_set`. [Django cache]
  - The default `LocMemCache` is per-process and "probably not a good choice for production," but fine for development. [Django cache]

**Recommended decision:**
- Write one module, `tmdb/client.py`, as the only place that talks to TMDB:
  - It uses an `httpx.Client(base_url="https://api.themoviedb.org/3", headers={"Authorization": f"Bearer {TMDB_TOKEN}"}, timeout=10)`. **`httpx` is the chosen library** (not `requests`) because it has a default timeout, so a forgotten argument can't hang a request.
  - `settings.TMDB_TOKEN = os.environ.get("TMDB_TOKEN", "")`. Set it once as a Windows user environment variable (`setx TMDB_TOKEN "<token>"`, then open a new terminal). No `.env` loader package is needed. The token is never hard-coded, committed, or sent to templates or JavaScript.
  - It exposes `search(query, page)`, `discover_anime(media_type, page)`, `get_movie(id)`, `get_tv(id)` and `get_configuration()`. `search` drops results whose `media_type` is `person`.
  - The token comes from a free TMDB account: Settings → API on themoviedb.org. [TMDB auth]
  - Wrap each call in `cache.get_or_set`. Suggested timeouts: search about 10 minutes, details about 24 hours, configuration about 7 days.
  - On HTTP 429 or timeout, return a friendly error partial rather than crashing.
- Build image URLs from cached `/configuration` data (`secure_base_url` + size + path) in one template filter.
- Use API v3 only; v4 is not needed.
- Add a footer/About page with a TMDB logo and this exact Terms-of-Use notice: "[App name] uses TMDB and the TMDB APIs but is not endorsed, certified, or otherwise approved by TMDB." The Terms wording is used instead of the shorter FAQ wording because it is the binding text.
- The project owner confirmed the project is non-commercial, so TMDB's free license applies and no separate agreement is needed.

**Reason for the decision:**
- One client module keeps all external calls in a single place that tests can mock (Q9) and that holds the cache, timeouts and error handling.
- The bearer token is the method TMDB's docs show and works across versions.
- Caching reduces latency and the chance of hitting 429s, and stays within the 6-month rule.
- The logo and notice are explicit license conditions.

---

## 8. Using HTMX for lists and search results

**Research question:** How should HTMX update lists and show live search results from Django?

**Sources:**
- htmx home (version info): https://htmx.org/
- htmx docs: https://htmx.org/docs/
- htmx Active Search example: https://htmx.org/examples/active-search/
- django-htmx docs index: https://django-htmx.readthedocs.io/en/latest/
- django-htmx installation: https://django-htmx.readthedocs.io/en/latest/installation.html
- django-htmx middleware: https://django-htmx.readthedocs.io/en/latest/middleware.html
- django-htmx HTTP tools: https://django-htmx.readthedocs.io/en/latest/http.html
- django-htmx tips: https://django-htmx.readthedocs.io/en/latest/tips.html
- Django 6.0 release notes (template partials): https://docs.djangoproject.com/en/6.1/releases/6.0/
- four.htmx.org: **fetched, but the page had no readable content about htmx 4 changes.**

**Important findings:**
- **Versions:** The current documented htmx is 2.0.11. htmx 4.0 "has been released" but is not tagged `latest` on npm. [htmx home]
- **Active search:** The official example uses `hx-trigger="input changed delay:500ms, keyup[key=='Enter'], load"`, `hx-target="#search-results"` and `hx-indicator=".htmx-indicator"`. [htmx active search] It now uses `input`, not the older `keyup changed delay:500ms`. `input` also fires on paste and clearing.
- **Swaps:** The default `hx-swap` is `innerHTML`. Other options are `outerHTML`, `beforebegin`, `afterbegin`, `beforeend`, `afterend`, `delete` and `none`. [htmx docs]
- **Request headers:** htmx sends `HX-Request: true`, `HX-Target`, `HX-Trigger`, `HX-Boosted` and `HX-Current-URL`. [htmx docs]
- **Response headers:** The server can reply with `HX-Redirect`, `HX-Trigger`, `HX-Push-Url` and `HX-Retarget`. [htmx docs]
- **OOB swaps:** Elements with `hx-swap-oob` in a response are swapped into the element with the matching `id`, which is useful for updating a counter alongside the main target. Table rows should be wrapped in `<template>`. [htmx docs]
- **History:** With `hx-push-url`, "you must be able to navigate to that URL and get a full page back." [htmx docs]
- **Caching:** If a response differs based on `HX-Request`, send `Vary: HX-Request`. [htmx docs]
- **Security:** htmx's first security rule is to escape all untrusted content. [htmx docs] Django templates auto-escape, so avoid `|safe` on TMDB text.
- **django-htmx (1.29.0):** Supports Django 5.2–6.1 and Python 3.11–3.15. [django-htmx install]
  - `HtmxMiddleware` adds `request.htmx`, which is truthy when `HX-Request` is "true". It exposes `.boosted`, `.target`, `.trigger` (htmx 2 only), `.current_url` and `.history_restore_request`. [django-htmx middleware]
  - HTTP helpers: `HttpResponseClientRedirect`, `HttpResponseClientRefresh`, `HttpResponseLocation`, `push_url`, `retarget`, `reswap` and `trigger_client_event`. [django-htmx http]
  - It vendors htmx and renders it with `{% htmx_script %}`. It advises against CDNs for extensions and recommends the CSRF token in `hx-headers` on `<body>`. [django-htmx tips]
- **Partials:** Django 6.0 added built-in `{% partialdef %}` / `{% partial %}` and the `"template.html#partial_name"` syntax for `render()`. [6.0 notes] django-htmx's tips show the same idea with django-template-partials. [django-htmx tips]

**Recommended decision:**
- Install django-htmx, add `HtmxMiddleware`, and load htmx with `{% htmx_script %}` (no `version` argument). That serves the vendored **htmx 2.0.10**. [django-htmx changelog: https://django-htmx.readthedocs.io/en/latest/changelog.html] Do not opt into htmx 4, which django-htmx still describes as beta.
- **Search:** Add an `<input type="search" name="q" hx-get="{% url 'search' %}" hx-trigger="input changed delay:500ms, keyup[key=='Enter']" hx-target="#results" hx-indicator="#spinner">`. Use `hx-get`, not the example's `hx-post`, because search is read-only.
  - The view renders `search.html#results` when `request.htmx` is true and the full `search.html` otherwise.
  - Add `hx-push-url="true"` so `/search?q=...` is bookmarkable. This works because the same URL renders a full page.
  - Add `Vary: HX-Request` with `django.views.decorators.vary.vary_on_headers("HX-Request")`.
- **List edits:** "Add to list", "mark watched" and "remove" buttons use `hx-post` and return the updated row (`hx-target="closest li"` `hx-swap="outerHTML"`), or `hx-swap="delete"` for removal.
  - Use an `hx-swap-oob` fragment to update counts such as "12 items" at the same time.
  - Every write endpoint is POST, CSRF-protected, and permission-checked (Q3/Q5).
- Use `HttpResponseClientRedirect` after actions that should leave the page, such as deleting a list.

**Reason for the decision:**
- Server-rendered partials keep all logic in Django views and templates, with no separate JavaScript front end.
- `request.htmx` plus Django 6 partials let one view and one template serve both full pages and fragments, which keeps `hx-push-url` and back-button behavior correct.
- GET for search and POST for changes follows HTTP semantics and lets CSRF protection work as designed.

---

## 9. Automated testing approach

**Research question:** Which testing tools and patterns should be used, covering the test runner, the test client, mocking TMDB, HTMX partials, permissions and coverage?

**Sources:**
- Django 6.1, Testing tools: https://docs.djangoproject.com/en/stable/topics/testing/tools/
- Django 6.1, Advanced testing (coverage integration): https://docs.djangoproject.com/en/stable/topics/testing/advanced/
- Python, unittest.mock: https://docs.python.org/3/library/unittest.mock.html
- pytest-django docs: https://pytest-django.readthedocs.io/en/latest/
- coverage.py docs: https://coverage.readthedocs.io/en/latest/
- coverage.py, Branch coverage: https://coverage.readthedocs.io/en/latest/branch.html
- factory_boy, ORM (Django) docs: https://factoryboy.readthedocs.io/en/stable/orms.html

**Important findings:**
- **`TestCase`:** Wraps each test in a transaction that is rolled back, so tests stay fast and isolated. [Django testing tools]
- **`setUpTestData`:** Creates shared data once per class and is faster than `setUp`. [Django testing tools]
- **Test client:**
  - `self.client` accepts `headers={...}` on `get()`/`post()`, so `headers={"HX-Request": "true"}` simulates an htmx request. [Django testing tools]
  - `force_login(user)` skips the auth flow for speed. [Django testing tools]
  - `assertContains`, `assertTemplateUsed` and `assertEqual(response.status_code, ...)` check responses. [Django testing tools]
- **Mocking:** Patch "where an object is looked up, not where it is defined." `patch` works as a decorator or context manager and replaces the target with a `MagicMock` by default. [unittest.mock]
- **pytest-django:** A pytest plugin that offers function-style tests and fixtures (`client`, `admin_client`, `rf`, `django_user_model`, `django_db` marker). "Existing unittest-style tests will still work." The latest version is 4.14.0. [pytest-django]
- **coverage.py:** Django documents `coverage run --source='.' manage.py test myapp`, then `coverage report`. [Django advanced testing] `coverage html` writes `htmlcov/index.html` [coverage.py], and `--branch` enables branch coverage. [coverage branch] The latest version is 7.18.0. [coverage.py]
- **factory_boy:** `DjangoModelFactory` builds model instances, with `django_get_or_create` for reuse and `Sequence` for unique values. [factory_boy]

**Recommended decision:**
- Use Django's built-in runner and `TestCase` (`python manage.py test`). pytest-django and factory_boy are not used. They are only alternatives, and the built-in tools cover every need here.
- **Never call the real TMDB in tests.** Patch the client functions where views import them, for example `@patch("catalog.views.tmdb.search", return_value=FAKE_RESULTS)`. Test `tmdb/client.py` itself by patching the `httpx.Client.get` call, including a 429 and a timeout case.
- **HTMX tests:** For each interactive view, check both paths:
  - Without the header, the response has the full page and the base template is used.
  - With `headers={"HX-Request": "true"}`, the response is only the fragment, with no `<html>`.
- **Permission tests:** For each list/group action, test the owner, an editor, a viewer, a non-member and an anonymous user. Expect 200/302 for allowed users and 403/404 or a redirect to login for everyone else. Also test the database constraints (self-friend and duplicate request raise `IntegrityError`).
- Run `coverage run --branch --source='.' manage.py test` and `coverage report -m`. Aim for high coverage of `permissions.py`, `tmdb/client.py` and views.
- Create test data with plain `User.objects.create_user()` and model `create()` calls in `setUpTestData`.

**Reason for the decision:**
- The built-in tools need no extra installs, and the Django docs cover them.
- Mocking the single TMDB module makes tests fast, deterministic and offline, and keeps them from using up rate limits.
- Permission and constraint tests protect the riskiest part of a social app, which is users seeing or editing data that isn't theirs.

---

## Review: open questions and how they were resolved

Reviewed 2026-12-10. Each item from the first draft was resolved or judged not to block implementation.

| # | Item | Resolution |
|---|------|------------|
| 1 | Django patch version (6.1.4 vs 6.1.5) | **Resolved.** Django 6.1 is installed in the project venv. Pin `Django>=6.1,<6.2`. Python 3.14.7 is supported. [Django install FAQ] |
| 2 | htmx version bundled by django-htmx | **Resolved.** django-htmx 1.29.0 serves htmx 2.0.10 by default; htmx 4 is opt-in beta. [django-htmx changelog] |
| 3 | AniList limits/terms | **Not applicable.** The project uses TMDB only (owner's decision). |
| 4 | Jikan and Kitsu docs | **Not applicable.** Neither will be used. |
| 5 | TMDB anime TV counts / data quality | **Non-blocking.** The filter parameters are documented for both TV and movies. Spot-check results once the TMDB token exists; it doesn't change any design. |
| 6 | Episode-group ("Absolute") orderings | **Resolved: out of scope.** Episode-level tracking is not part of the project; progress is the `WatchEntry` status. |
| 7 | Order-independent friend uniqueness on SQLite | **Resolved.** Tested on Django 6.1 / SQLite 3.50.4. `UniqueConstraint(Least(...), Greatest(...))` blocks reverse duplicates (Q4). |
| 8 | TMDB key confidentiality | **Resolved.** The token lives only in a server-side environment variable. This is standard practice even without an explicit TMDB clause. |
| 9 | TMDB commercial status | **Resolved.** The owner confirmed the project is non-commercial, so no separate agreement is needed. |
| 10 | Exact TMDB notice wording | **Resolved.** Use the Terms-of-Use wording (Q7). |
| 11 | Database choice (SQLite vs PostgreSQL) | **Resolved.** SQLite only; it meets Django 6.1's 3.37.0 minimum. [Django databases] |
| 12 | Sign-up form with a custom user model | **Resolved.** Subclass `UserCreationForm` with `Meta.model = User`. [Customizing auth] |

**Remaining before implementation (setup, not research):** create a free TMDB account and API Read Access Token, and set it as the `TMDB_TOKEN` environment variable.

**Technologies deliberately not used:** AniList, Jikan, Kitsu, PostgreSQL, `requests`, python-dotenv, django-guardian, django-rules, pytest-django, factory_boy, htmx 4, any JavaScript or CSS framework.
