# PRD: Entertainment Tracking & Social App

Source of technical decisions: RESEARCH.md (finalized 2026-12-10).

## Problem Statement

People who watch movies, TV shows and anime lose track of what they have seen, what they are partway through and what they want to watch next. Notes apps and spreadsheets don't know anything about the titles themselves, so users have to type titles in by hand and look up posters and details elsewhere. Watching is also social: friends want to know what each other is watching, build "to watch" lists together, and coordinate what a group will watch next. Existing tools usually do only one of these well. Anime fans in particular end up using a separate site from their movie and TV tracker.

## Solution

A web app where a user signs up, searches a single catalog of movies, TV shows and anime (powered by TMDB), and records a status and optional rating for each title. Users add each other as friends, create watch lists that they can share with collaborators in different roles, and form watch groups that have a shared list and show each member's status for each title on it. The interface is server-rendered and stays responsive without full page reloads: search results appear as the user types, and list changes update in place.

## User Stories

### Accounts and access
1. As a visitor, I want to create an account with a username and password, so that my lists and activity are saved to me.
2. As a visitor, I want to log in, so that I can get back to my data.
3. As a logged-in user, I want to log out, so that nobody else using this computer can act as me.
4. As a visitor, I want to see the home, login, sign-up and about pages without logging in, so that I can learn what the app is before joining.
5. As a visitor who opens any other page, I want to be sent to the login page and returned to that page afterwards, so that private data is never shown to anonymous users.

### Searching and browsing titles
6. As a user, I want search results for movies and TV shows to appear as I type, so that I can find a title quickly without submitting a form.
7. As a user, I want search to also run when I press Enter, so that I can search immediately.
8. As a user, I want people (actors, directors) left out of search results, so that I only see things I can watch.
9. As a user, I want to see a poster, title, type (movie or TV) and release date in each result, so that I can tell similar titles apart.
10. As a user, I want the search URL to update as I search, so that I can bookmark or share a search and use the back button.
11. As an anime fan, I want an "Anime" browse page listing Japanese animated TV shows and movies, so that I can find anime without a separate site.
12. As a user, I want to open a title's detail page, so that I can see its overview and details before deciding to track it.
13. As a user, I want to see a friendly message when the movie database is slow or unavailable, so that the app doesn't just crash.

### Personal tracking
14. As a user, I want to mark a title as planned, watching, completed or dropped, so that I know where I stand with it.
15. As a user, I want to change a title's status from search results, its detail page or my lists without a page reload, so that tracking is fast.
16. As a user, I want to give a title an optional rating from 1 to 10, so that I can remember how much I liked it.
17. As a user, I want to see all my tracked titles filtered by status, so that I can see what I'm watching or planning next.
18. As a user, I want to have only one status per title, so that my history never contradicts itself.

### Friends
19. As a user, I want to send a friend request to another user, so that we can connect.
20. As a user, I want to see my incoming and outgoing pending friend requests, so that I can respond to or track them.
21. As a user, I want to accept or decline an incoming request, so that I control who my friends are.
22. As a user who sends a request to someone who already sent me one, I want the two of us to simply become friends, so that we don't end up with two requests.
23. As a user, I want to be told when we are already friends or a request is already pending, so that I don't send duplicates.
24. As a user, I want to be prevented from friending myself.
25. As a user, I want to see my friends list, so that I know who I'm connected to.
26. As a user, I want to unfriend someone, so that I can end the connection; either of us can send a new request later.
27. As a user whose request was declined, I want to be able to send a new request later.

### Collaborative watch lists
28. As a user, I want to create a named watch list, so that I can group titles (for example "Horror month").
29. As a list owner, I want to set the list's visibility to private, friends or public, so that I control who can see it.
30. As a list owner, I want to add other users as editors or viewers, so that we can build the list together or share it read-only.
31. As a list owner, I want to change a member's role or remove them, so that I can manage collaboration.
32. As a list owner, I want to rename or delete my list, so that I can keep my lists tidy.
33. As an owner or editor, I want to add a title to a list from search or its detail page, so that building lists is quick.
34. As an owner or editor, I want to remove a title from a list and see it disappear immediately, so that editing feels instant.
35. As an owner or editor, I want to add a short note to a list item, so that collaborators know why it was added.
36. As a list member, I want to see who added each item, so that I know whose suggestion it was.
37. As a list member, I want the item count to update as items are added or removed, so that the page stays accurate.
38. As a user, I want a title to appear at most once in a list, so that lists don't get duplicates.
39. As a viewer, I want to see the list without edit controls, so that I can't change it by accident.
40. As a user without access, I want a list I'm not allowed to see to look like it doesn't exist, so that private lists stay private.

### Watch groups
41. As a user, I want to create a watch group with a name and description, so that my friends and I can coordinate what we watch.
42. As a group creator, I want to be the group's admin automatically, so that I can manage it.
43. As a group admin, I want to invite my friends to the group, so that only people I know can join.
44. As a user, I want to see my pending group invites and accept or decline them, so that I choose which groups I join.
45. As a group admin, I want to be unable to send a second pending invite to the same person, so that invites aren't spammed.
46. As a group member, I want the group to have its own shared watch list that every member can edit, so that we can decide what to watch together.
47. As a group member, I want to see each member's status (planned, watching, completed, dropped) for each title on the shared list, so that I know who has seen what.
48. As a group member, I want my status in the group to come from my own personal tracking, so that I only have to update it in one place.
49. As a group member, I want to see who is in the group and their role, so that I know who I'm watching with.
50. As a group member, I want to leave a group, so that I'm not stuck in groups I no longer use.
51. As a group admin, I want to remove a member, so that I can manage the group.

### Attribution
52. As a user, I want to see the TMDB logo and notice on the about page and in the footer, so that the data source is credited as TMDB requires.

## Implementation Decisions

**Stack:** Python 3.14, Django 6.1, SQLite, Django templates with htmx 2 served by django-htmx. The only third-party packages are django-htmx, httpx and coverage. There is no JavaScript framework, CSS framework or second entertainment API.

**Apps / components:**
- **Accounts:** custom user model (subclass of `AbstractUser`), set before the first migration. Sign-up form subclasses `UserCreationForm` with its model pointed at the custom user. Registered in the admin with the standard user admin.
- **TMDB client:** a single module that is the only code to talk to TMDB. It uses API v3 with the Read Access Token as a Bearer header, read from the `TMDB_TOKEN` environment variable into settings. It exposes search, anime discovery, movie details, TV details and configuration. It drops `person` results from search, sets a request timeout, and turns timeouts and HTTP 429 into a clean error the views can render.
- **Catalog:** search, anime browse and title detail views, plus the local `MediaItem` table.
- **Tracking:** `WatchEntry` and the "my titles" views.
- **Social:** friend requests, friends list, watch lists, list membership, watch groups and invites.
- **Permissions:** one module of plain functions (`can_view_list`, `can_edit_list`, `can_manage_list` and group equivalents) used by every list and group view.

**Models:**
- `MediaItem`: media type (movie/tv), TMDB ID, title, poster path, release date, last fetched time. Unique on (media type, TMDB ID). Created with get-or-create the first time a user saves a title, and refreshed from TMDB when older than 30 days (TMDB forbids caching beyond 6 months).
- `WatchEntry`: user, media item, status (planned/watching/completed/dropped), rating (1–10 or empty), updated time. Unique on (user, media item); a database check limits the rating range. Indexed on (user, status).
- `FriendRequest`: from user, to user, status (pending/accepted), created time. A check constraint blocks self-friending, and a unique constraint on the least and greatest of the two user IDs blocks duplicates in either direction (verified on SQLite). Declining or unfriending deletes the row. A `friends_of(user)` helper returns accepted friends.
- `WatchList`: owner, name, visibility (private/friends/public), created time; members through `ListMembership`.
- `ListMembership`: list, user, role (owner/editor/viewer), unique on (list, user).
- `ListItem`: list, media item, added by, added time, note; unique on (list, media item).
- `WatchGroup`: name, description, created by, shared list (one-to-one with `WatchList`, created with the group), created time; members through `GroupMembership`. Named `WatchGroup` to avoid confusion with Django's built-in `auth.Group`.
- `GroupMembership`: group, user, role (admin/member), joined time; unique on (group, user).
- `GroupInvite`: group, invited user, invited by, status (pending/accepted/declined), created time; partial unique constraint allows only one pending invite per user per group.
- Status and role fields use Django `TextChoices`. Constraints use the current `condition=` form of `CheckConstraint`.

**Authorization rules:**
- Login is required everywhere by default (`LoginRequiredMiddleware`); only home, login, sign-up and about are marked public.
- List: the owner manages (rename, delete, members, roles); owner and editors add and remove items; viewers read. Members of the list's group count as editors. Non-members can read only if visibility allows (friends of the owner for "friends", anyone logged in for "public").
- Group: admins invite (friends only) and remove members; members view the group and edit the shared list; any member can leave.
- Querysets are filtered by these rules, so anything a user may not see returns 404. A forbidden write returns 403.

**URLs, forms and htmx behavior:**
- Every change is a POST protected by CSRF. The CSRF token is sent with htmx requests through `hx-headers` on the page body. Logout is a POST form in the navigation bar.
- Search is a GET with the query in the URL. The input triggers on `input changed delay:500ms` and on Enter, shows a loading indicator, and pushes the URL. The same view returns only the results partial for htmx requests and the full page otherwise, and sends `Vary: HX-Request`.
- Status changes and list add/remove buttons use `hx-post`. They swap the updated row (`outerHTML`), or delete the row on removal, and update counts with an out-of-band swap.
- Actions that leave the page (such as deleting a list) use an htmx client redirect.
- Template partials use Django 6's built-in `partialdef`, so one template serves both the full page and the fragment.
- TMDB text is rendered with Django auto-escaping and is never marked safe.

**TMDB usage:**
- Responses are cached with Django's default local-memory cache: search about 10 minutes, details about 24 hours, configuration about 7 days.
- Image URLs are built from the configuration's secure base URL plus a size, in one template filter.
- The anime browse page uses discover for TV and movies with genre 16 (Animation) and origin country JP, using TMDB's default season numbering.
- Attribution: TMDB logo and the notice "[App name] uses TMDB and the TMDB APIs but is not endorsed, certified, or otherwise approved by TMDB." The project is non-commercial, so TMDB's free license applies.

**Testing:**
- Django `TestCase` and the test client, run with `manage.py test`. The TMDB client is mocked in every view test, and the client itself is tested by mocking the HTTP call, including the timeout and 429 cases.
- Every interactive view is tested both as a normal request (full page) and with the `HX-Request` header (fragment only).
- For each list and group action, permissions are tested for owner, editor, viewer, non-member and anonymous users. Database constraints are tested by checking that bad rows raise `IntegrityError`.
- Branch coverage is measured with coverage.py.

## Out of Scope

- Episode-by-episode or season progress tracking, and TMDB episode groups / "absolute" anime ordering.
- Any anime API other than TMDB (AniList, Jikan, Kitsu).
- Commercial use, ads or payments.
- PostgreSQL or any database server; production deployment and hosting.
- Real-time features (live updates pushed to other users, chat, notifications by email or push).
- Activity feeds, comments, reviews longer than a rating, recommendations.
- Social login, password reset by email and email verification.
- Object-permission libraries (django-guardian, django-rules), pytest-django, factory_boy, python-dotenv, htmx 4, JavaScript or CSS frameworks.
- Inviting non-friends to groups.

## Further Notes

- Before implementation, the developer needs a free TMDB account and an API Read Access Token set as the `TMDB_TOKEN` environment variable (on Windows: `setx TMDB_TOKEN "<token>"`, then open a new terminal).
- The custom user model must exist before the first `migrate`; adding it later is expensive.
- Once a token exists, spot-check the anime browse results for a few known shows. This doesn't change the design.
- All source links and evidence for these decisions are in RESEARCH.md.
