# Watchparty

Watchparty is a web app for keeping track of the movies, TV shows and anime you watch, and sharing that with friends. Title data and images come from [The Movie Database (TMDB)](https://www.themoviedb.org/).

It's a **non-commercial student project** built with Django and htmx. The interface is designed for **desktop browsers only**.

## Main features

- **Accounts:**
  - Sign up with just a username and password. Usernames are unique ignoring capitals, and you can log in with any capitals.
  - Every page except home, about, sign-up and login needs you to be logged in.
- **Search and browse:**
  - Search results drop down as you type, and pressing Enter opens a full results page.
  - Browse has All (TMDB's trending titles), Movies, TV and Anime tabs.
  - Each title has a detail page.
  - Anime means TMDB's Animation genre plus Japanese origin or language.
- **Tracking:**
  - Mark any title Planned, Watching, Completed or Dropped with one click, without the page reloading.
  - Rate Completed and Dropped titles from 1 to 10. Marking a title Completed asks for a rating straight away, and ratings are kept when the status changes.
  - The dashboard shows Continue watching, My titles and Recently completed. The My Titles page filters by status.
- **Friends:**
  - Send a request by exact username; there's no browsing or searching of users.
  - Accept or decline requests, and unfriend people.
  - Profiles show a friend's titles by status and the titles you have in common.
  - Each user has a privacy setting: **Friends** (the default) or **Only me**.
- **Collaborative lists:**
  - Create named lists and add titles with the **+ List** menu.
  - Add friends as **editors** or **viewers**.
  - Set visibility to private, friends or public.
  - Add notes to items, and see who added each one.
- **Watch groups:**
  - Groups have up to 20 members, counting pending invites. You can only invite friends.
  - Each group has a shared list that every member can edit.
  - A grid shows each member's status for each shared title. It's the one exception to "Only me" privacy, and covers shared-list titles only.
  - The admin can remove members or delete the group; members can leave.
- **Resilience:** if TMDB is down, search and browse show a friendly message. Everything else keeps working from the titles stored locally.

## Technology stack

| Part | What the project uses |
|---|---|
| Language | Python 3.14 (developed on 3.14.7) |
| Web framework | Django 6.1 (`Django==6.1.4`) |
| Interactivity | htmx 2, bundled by `django-htmx==1.29.0` (no Node.js or JavaScript build step) |
| TMDB client | `httpx==0.29.0`, used only in `catalog/tmdb.py` |
| Database | SQLite (`db.sqlite3` in the project folder) |
| Tests | Django's built-in test runner, with `coverage==7.18.0` |

The full pinned list, including indirect dependencies, is in `requirements.txt`.

## Prerequisites

- **Python 3.14** with `pip`.
- **A TMDB API Read Access Token.** Create a free account at themoviedb.org, then go to *Settings → API*. Use the long **API Read Access Token**, not the shorter "API Key". Without a token, the app runs but search, browse and title pages show "unavailable" messages.
- **A desktop web browser.**

The commands below are for **Windows PowerShell**, which the project was developed with. On macOS or Linux, use `python3` and `source .venv/bin/activate` instead.

## Installation

Open PowerShell in the project folder, the one that contains `manage.py`. Then do each step below in order.

### 1. Create and activate the virtual environment

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
```

PowerShell may refuse to run the activation script. If so, allow scripts for your user once, then activate again:

```powershell
Set-ExecutionPolicy -Scope CurrentUser RemoteSigned
```

The rest of this README assumes the environment is active, which shows as `(.venv)` at the start of the prompt.

### 2. Install the dependencies

```powershell
python -m pip install -r requirements.txt
```

### 3. Configure environment variables

The app reads its settings from **environment variables only**:

| Variable | Needed? | What it does |
|---|---|---|
| `TMDB_TOKEN` | Yes, for search, browse and title pages | Your TMDB API Read Access Token. It's only used on the server and never sent to the browser. |
| `DJANGO_SECRET_KEY` | Optional for local use | Django's secret key. If it isn't set, a public development placeholder is used. Set a real one anywhere other than your own computer. |
| `DJANGO_DEBUG` | Optional | Debug mode is **on** by default. Set it to `0`, `false` or `no` to turn it off (see [Important limitations](#important-limitations)). |

> **Note:** the project does **not** read `.env` files, because it doesn't use python-dotenv. A `.env` file in the folder has no effect. Set the variables in your shell or in Windows.

**For the current PowerShell window only:**

```powershell
$env:TMDB_TOKEN = "<your TMDB API Read Access Token>"
```

**To save it for your Windows user,** so every new terminal has it:

```powershell
[Environment]::SetEnvironmentVariable("TMDB_TOKEN", "<your TMDB API Read Access Token>", "User")
```

Then open a **new** PowerShell window, which is what picks up the change, and activate the environment again.

**Never commit your token.** `.gitignore` excludes `.env`, `db.sqlite3` and `.venv/`.

### 4. Set up the database (migrations)

The database is a SQLite file, `db.sqlite3`, which Django creates on first use. To create or update its tables:

```powershell
python manage.py migrate
```

Run the same command again whenever you pull changes that include new migrations. To check that the models and migrations agree, and that every migration has been applied:

```powershell
python manage.py makemigrations --check --dry-run
python manage.py showmigrations
```

The first should say `No changes detected`, and every line of the second should show `[X]`.

### 5. Create an administrator account

```powershell
python manage.py createsuperuser
```

It asks for a username, an email address (you can leave it blank) and a password. Passwords must pass Django's standard checks: at least 8 characters, not too common, not all numbers, and not too similar to the username.

The admin site is at http://127.0.0.1:8000/admin/. Admins use it to manage users, lists, groups and stored titles, including:
- **Resetting a user's password:** open the user, then follow the password form link. The app has no email-based reset.
- **Deleting a user:** their tracking, friendships, memberships, invites, own lists and groups they administer are deleted with them. Items they added to other people's lists stay, shown as "added by a deleted user."

### 6. Start the development server

```powershell
python manage.py runserver
```

Then open http://127.0.0.1:8000/. Only `localhost` and `127.0.0.1` are allowed hosts. Stop the server with `Ctrl+C`.

If search says it's unavailable, the server probably can't see `TMDB_TOKEN`. Stop it, set the variable in that same window (or open a new window after saving it for your user), and start it again.

## Running the automated tests

```powershell
python manage.py test
```

- **Tests never contact TMDB.** Every TMDB call is mocked, so the suite passes offline and needs no token.
- **There are 271 tests,** and the full run takes about two minutes.
- **Tests use a separate temporary database,** so they don't touch `db.sqlite3`.

To run one app's tests or a single test module:

```powershell
python manage.py test lists
python manage.py test groups.tests.test_grid
```

**Coverage** (application code is at 100% line and branch coverage):

```powershell
coverage run --branch --source=. manage.py test
coverage report -m
```

**Django's system checks:**

```powershell
python manage.py check
```

## Formatting and lint checks

**No linter or formatter (such as ruff, flake8 or black) is part of this project.** The project only uses the packages in `requirements.txt`, and adding another needs the project owner's approval.

The checks that work with what's installed:

```powershell
# Every Python file compiles, with warnings treated as errors
python -W error -m compileall -q -f accounts catalog core friends groups lists tracking config manage.py

# No inconsistent tabs and spaces
python -m tabnanny accounts catalog core friends groups lists tracking config

# Django's configuration checks
python manage.py check
```

Code follows PEP 8 and Django's coding style (4-space indents, lines up to 119 characters). See `CLAUDE.md`, "Coding standards."

## Sample data and sample accounts

**The project ships with no sample data:** no fixtures, seed scripts or built-in accounts. Title data always comes live from TMDB. To try the social features, create a few accounts yourself:

1. **Create an admin** with `python manage.py createsuperuser` (step 5).
2. **Sign up three test users** at http://127.0.0.1:8000/accounts/signup/. You choose the usernames and passwords; the project's planning documents use MayaChen, SamOkafor and PriyaPatel as examples.

   Each browser keeps one login at a time, so use a separate browser, browser profile or private window for each user.
3. **Make friends.** As the first user, open **Friends** and send requests to the other two by exact username. Then accept them as those users.
4. **Track some titles.** Search (for example "Dune"), and set statuses and ratings.
5. **Try lists and groups:**
   - create a list from **Lists**, and add the others as editor and viewer;
   - create a group from **Groups**, and invite the others, who accept from their dashboard or Groups page;
   - add titles to the group's shared list with **+ List**;
   - switch one user's privacy to **Only me** on their profile and see how the profile, friend card and group grid change.

The step-by-step test plan for every feature is the "Browser verification" checklist at the end of Phase 12 in `IMPLEMENTATION_PLAN.md`.

## Important limitations

- **Desktop only.** There are no phone or tablet layouts.
- **Local development only.** The project isn't set up for deployment:
  - It uses SQLite and Django's development server, and `ALLOWED_HOSTS` only allows `localhost` and `127.0.0.1`.
  - With `DJANGO_DEBUG=0`, the development server stops serving CSS and images. Serving them would need `collectstatic` plus a web server or an extra package, and neither is set up.
  - `python manage.py check --deploy` lists the HTTPS and cookie settings a real deployment would need.
- **TMDB is required** for search, browse and title detail pages. Without a valid token, or during a TMDB outage, those pages show a friendly message.
  - Everything else, including the dashboard, My Titles, lists, friends, groups and profiles, works from local data.
  - Failed requests aren't retried automatically.
  - Responses are cached in memory per server process: search for 10 minutes, browse for 1 hour, details for 24 hours, configuration for 7 days. Restarting the server clears the cache.
- **Stored title data is kept small and refreshed.** The app keeps a small copy of each title (title, poster, year and similar). It's refreshed from TMDB after 30 days, because TMDB's terms don't allow keeping data longer than 6 months.
- **No email.** There's no email address at sign-up, no email password reset and no notifications. An admin resets forgotten passwords in the admin site.
- **Users can't delete their own accounts.** Only an admin can.
- **Social rules are deliberately simple:**
  - you can't search or browse for users (exact username only);
  - only friends can be added to lists or invited to groups;
  - a group has one admin, who can't leave (only delete the group);
  - list owners can't leave their own lists;
  - there's one account-level privacy setting.
- **Whole titles only.** There's no tracking by episode or season, no watch dates and no rewatch counts.
- **No live updates.** Other users' changes appear when you reload or navigate.
- **TMDB terms.** TMDB's free API is for non-commercial use, and the app must show TMDB's logo and notice. It shows them in the footer and on the About page:

  > Watchparty uses TMDB and the TMDB APIs but is not endorsed, certified, or otherwise approved by TMDB.

## Project documents

| File | Contents |
|---|---|
| `prd/entertainment-tracker.md` | Requirements: the 77 user stories and the rules |
| `RESEARCH.md` | Technical research and the reasons for each choice |
| `IMPLEMENTATION_PLAN.md` | The 13 build phases, with tests and browser checklists |
| `PROTOTYPE.md`, `prototypes/dashboard.html` | The chosen visual design |
| `CLAUDE.md` | Development rules for the project |
| `PROMPTS.md` | A log of each AI-assisted development session |
