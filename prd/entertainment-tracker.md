# PRD: Watchparty, an Entertainment Tracking & Social App

Sources of decisions:
- RESEARCH.md: technical research, finalized 2026-12-10 and updated with the requirements interview;
- PROTOTYPE.md: dashboard layout, Version A "Control Room" chosen;
- requirements interview with the project owner, 2026-12-10.

## Problem Statement

People who watch movies, TV shows and anime lose track of what they have seen, what they are partway through and what they want to watch next. Notes apps and spreadsheets don't know anything about the titles themselves, so users have to type titles in by hand and look up posters and details elsewhere. Watching is also social: friends want to know what each other is watching, build "to watch" lists together, and coordinate what a group will watch next. Existing tools usually do only one of these well. Anime fans in particular end up using a separate site from their movie and TV tracker.

## Solution

Watchparty is a web app where a user signs up with a username and password, searches a single catalog of movies, TV shows and anime (powered by TMDB), and records a status for each title. Completed and dropped titles can also get a rating. Users add each other as friends by exact username and see what their friends are watching, unless a friend has made their activity private. They create watch lists that friends can collaborate on as editors or viewers, and form watch groups of up to 20 people with a shared list that shows each member's status for each title on it. The interface is server-rendered with a sidebar layout and stays responsive without full page reloads: search results drop down as the user types, and list changes update in place. Everything except searching and title details keeps working even when TMDB is unavailable.

## User Stories

### Accounts and access
1. As a visitor, I want to create an account with just a username and password, so that I can start quickly without giving out my email.
2. As a visitor, I want to be told when a username is already taken, even if it differs only in capital letters, so that nobody can create a lookalike of an existing user.
3. As a user, I want my username to display with the capitals I chose, so that it looks the way I want.
4. As a user, I want to log in with my username regardless of capitals, so that typing `mayachen` instead of `MayaChen` still works.
5. As a logged-in user, I want to log out, so that nobody else using this computer can act as me.
6. As a visitor, I want to see the home, login, sign-up and about pages without logging in, so that I can learn what the app is before joining.
7. As a visitor who opens any other page, I want to be sent to the login page and returned to that page afterwards, so that private data is never shown to anonymous users.
8. As a user who forgot my password, I want an admin to be able to reset it, so that I'm not locked out permanently.

### Profiles and privacy
9. As a user, I want a privacy setting with the options "Friends" (the default) and "Only me", so that I control who sees my tracked titles and ratings.
10. As a user with "Only me" set, I want my profile and friend card to say my activity is private, so that friends understand why they see nothing.
11. As a user, I want to open any user's profile page, so that I can see who they are and what we share.
12. As a user viewing a friend's profile, I want to see their tracked titles by status (if their privacy allows), our titles in common, and the lists I'm allowed to see, so that I can explore their taste.
13. As a user viewing a non-friend's profile, I want to see only their username, a "Send request" button and their public lists, so that strangers' activity stays private.
14. As a user, I want my profile's friend button to reflect our relationship (Send request, Request pending or Unfriend), so that I always know where we stand.
15. As a user, I want to change my privacy setting on my own profile, so that I can change my mind at any time.

### Searching and browsing titles
16. As a user, I want search results for movies and TV shows to drop down under the search box as I type, from any page, so that I can find a title quickly.
17. As a user, I want pressing Enter in the search box to open a full search results page, so that I can see more results, page through them and bookmark the search.
18. As a user, I want typing in the search box not to fill my browser history, so that the back button still works as expected.
19. As a user, I want people (actors, directors) and adult titles left out of search results, so that I only see things I would watch.
20. As a user, I want to see a poster, title, type (movie, TV or anime) and release year in each result, so that I can tell similar titles apart.
21. As an anime fan, I want an "Anime" tab on the Browse page listing Japanese animated TV shows and movies, so that I can find anime without a separate site.
22. As a user, I want to open a title's detail page, so that I can see its overview and details before deciding to track it.
23. As a user, I want a friendly message when search is unavailable because TMDB is down, so that I know to try again later.
24. As a user, I want a title's detail page to still show its basic information (title, poster, year) when TMDB is down, so that the page is never blank.
25. As a user, I want my dashboard, titles, lists, friends, groups and profiles to keep working when TMDB is down, so that an outage doesn't stop me using the app.

### Personal tracking
26. As a user, I want to mark a title as planned, watching, completed or dropped, so that I know where I stand with it.
27. As a user, I want to change a title's status with one click from search results, its detail page, my dashboard or my lists, without a page reload, so that tracking is fast.
28. As a user, I want to stop tracking a title, so that it disappears from my titles (it stays on any lists it's on).
29. As a user, I want to rate a completed or dropped title from 1 to 10, so that I remember how much I liked it, or why I quit.
30. As a user, I want to be asked for a rating right after I mark a title completed, so that rating takes no extra effort.
31. As a user, I want my rating kept if I change a title's status (for example, to rewatch it), so that I never lose it by accident.
32. As a user, I want the app to remember when I completed each title, so that "Recently completed" stays in the right order even if I change a rating later.
33. As a user, I want "Continue watching" to show the titles I'm watching, most recently updated first, so that I can pick up where I left off.
34. As a user, I want to see all my tracked titles filtered by status, so that I can see what I'm watching or planning next.
35. As a user, I want only one status per title, so that my history never contradicts itself.

### Friends
36. As a user, I want to send a friend request by typing someone's exact username (capitals ignored), so that I can connect with people I know.
37. As a user, I want to be told "No user with that username" when the name doesn't exist, so that I know to check the spelling.
38. As a user, I want nobody to be able to browse or search the list of users, so that strangers can't find and spam me.
39. As a user, I want to see my incoming and outgoing pending friend requests, so that I can respond to or track them.
40. As a user, I want to accept or decline an incoming request, so that I control who my friends are.
41. As a user who sends a request to someone who already sent me one, I want the two of us to simply become friends, so that we don't end up with two requests.
42. As a user, I want to be told when we are already friends or a request is already pending, so that I don't send duplicates.
43. As a user, I want to be prevented from friending myself.
44. As a user, I want to see my friends with what each is watching now and how many titles we've both completed, so that I know what they're into and what we share.
45. As a user, I want to unfriend someone, and be told that we'll both stay in any shared lists or groups unless we leave them, so that unfriending has no surprise side effects.
46. As a user whose request was declined, or who was unfriended, I want to be able to send a new request later.

### Collaborative watch lists
47. As a user, I want to create a named watch list (for example "Horror month"), so that I can group titles.
48. As a user, I want to be stopped from creating two lists with the same name (capitals ignored), so that my lists are easy to tell apart. Friends can still use the same name for their own lists.
49. As a list owner, I want to set the list's visibility to private (members only), friends (my friends) or public (anyone logged in), so that I control who can see it.
50. As a list owner, I want to add my friends directly as editors or viewers, so that we can build the list together or share it read-only.
51. As a list owner, I want to change a member's role or remove them, so that I can manage collaboration.
52. As a list owner, I want to rename or delete my list, so that I can keep my lists tidy.
53. As a list member, I want to leave a list, so that I'm not stuck on lists I didn't want.
54. As an owner or editor, I want to add a title to a list from search, a detail page or my dashboard, so that building lists is quick.
55. As an owner or editor, I want to remove a title from a list and see it disappear immediately, so that editing feels instant.
56. As an owner or editor, I want to add a short note to a list item, so that collaborators know why it was added.
57. As a list member, I want to see who added each item, shown as "a deleted user" if that account was removed, so that I know whose suggestion it was.
58. As a list member, I want the item count to update as items are added or removed, so that the page stays accurate.
59. As a user, I want a title to appear at most once in a list, and to be told "Already on this list" if I try to add it again.
60. As a viewer, I want to see the list without edit controls, and not see it in my "Add to list" menu, so that I can't change it by accident.
61. As a user without access, I want a list I'm not allowed to see to look like it doesn't exist, so that private lists stay private.

### Watch groups
62. As a user, I want to create a watch group with a name and description, so that my friends and I can coordinate what we watch.
63. As a user, I want to be stopped from creating two groups with the same name (capitals ignored).
64. As a group creator, I want to be the group's only admin automatically, so that it's always clear who manages it.
65. As a group admin, I want to invite my friends, so that only people I know can join.
66. As a group admin, I want to be unable to send a second pending invite to the same person, so that invites aren't spammed.
67. As a group admin, I want inviting to stop when the group reaches 20 members (pending invites included), so that the group stays a manageable size.
68. As an invited user, I want the invite to tell me that group members will see my status for titles on the shared list, so that I know what joining shares.
69. As a user, I want to see my pending group invites and accept or decline them, so that I choose which groups I join.
70. As a group member, I want the group to have its own shared watch list that every member can edit, so that we can decide what to watch together.
71. As a group member, I want to see each member's status for each title on the shared list, even for members whose privacy is "Only me", so that the group can coordinate.
72. As a group member, I want my status in the group to come from my own personal tracking, so that I only have to update it in one place.
73. As a group member, I want to see who is in the group and their role, so that I know who I'm watching with.
74. As a group member, I want to leave a group, so that I'm not stuck in groups I no longer use.
75. As a group admin, I want to remove a member, so that I can manage the group.
76. As a group admin, I want to delete the group (and its shared list) instead of leaving it, so that a group is never left without an admin.

### Attribution
77. As a user, I want to see the TMDB logo and notice on the about page and in the footer, so that the data source is credited as TMDB requires.

## Implementation Decisions

**Stack:** Python 3.14, Django 6.1, SQLite, Django templates with htmx 2 served by django-htmx. The only third-party packages are django-htmx, httpx and coverage. There is no JavaScript framework, CSS framework or second entertainment API. The project gets its own virtual environment; the currently active one is in a separate folder.

**Layout convention:** Version A, "Control Room", from PROTOTYPE.md:
- a fixed left sidebar with the brand, six navigation links (Home, Browse, My Titles, Lists, Friends, Groups) with pending-count badges, and the account menu (Profile, Log out);
- a top bar with the search box and its results dropdown, plus "New list" and "New group";
- content in cards on a grid, with compact tables for lists of titles;
- dark theme with a violet accent and the status colors (watching blue, planned gray, completed green, dropped red);
- About and the TMDB notice in the footer.

**Apps / components:**
- **Accounts:**
  - A custom user model (subclass of `AbstractUser`), created before the first migration, with an activity privacy setting (friends / only me, default friends) and a case-insensitive unique rule on the username.
  - The sign-up form subclasses `UserCreationForm` (username and password only); the inherited form already rejects usernames that differ only in case.
  - A custom user manager makes login ignore capitals.
  - Registered in the admin with the standard user admin, which is also how forgotten passwords are reset.
  - Profile view.
- **TMDB client:**
  - A single module that is the only code to talk to TMDB. It uses API v3 with the Read Access Token as a Bearer header, read from the `TMDB_TOKEN` environment variable into settings.
  - It exposes search, anime discovery, movie details, TV details and configuration.
  - Search drops `person` results and excludes adult content.
  - It sets a request timeout and turns timeouts and HTTP 429 into a clean error the views can render. There are no automatic retries.
- **Catalog:** search (one view for both the dropdown and the full page), Browse with All (TMDB's weekly trending titles), Movies and TV (popular titles) and Anime (Japanese animation, with a TV/Movies toggle) tabs, the title detail view, and the local `MediaItem` table.
- **Tracking:** `WatchEntry` and the "My titles" views.
- **Social:** friend requests, the friends list, profiles, watch lists, list membership, watch groups and invites.
- **Permissions:** one module of plain functions used by every list, group and profile view:
  - activity visibility;
  - viewing, editing and managing a list;
  - group equivalents.

**Models:**
- `User`: Django's username and password fields, plus the activity privacy setting. Usernames are unique ignoring case. Email is not collected.
- `MediaItem`:
  - Fields: media type (movie/tv), TMDB ID, title, poster path, release date, last fetched time.
  - Unique on (media type, TMDB ID).
  - Created with get-or-create the first time a user saves a title, and refreshed from TMDB when older than 30 days (TMDB forbids caching beyond 6 months). A failed refresh is skipped and retried later.
- `WatchEntry`:
  - Fields: user, media item, status (planned/watching/completed/dropped), rating (whole number 1–10 or empty), completed time, updated time.
  - Unique on (user, media item). A database check limits the rating range. Indexed on (user, status).
  - The completed time is set automatically when the status becomes completed and cleared otherwise.
  - Ratings can be set only on completed and dropped titles. They're kept through status changes and shown only on those two statuses.
- `FriendRequest`:
  - Fields: from user, to user, status (pending/accepted), created time.
  - A check constraint blocks self-friending, and a unique constraint on the least and greatest of the two user IDs blocks duplicates in either direction (verified on SQLite).
  - Declining or unfriending deletes only this row.
  - A `friends_of(user)` helper returns accepted friends.
- `WatchList`: owner, name, visibility (private/friends/public), created time, and group (set only for a watch group's shared list; such lists are hidden from the Lists pages). Names are unique per owner, ignoring case. Members through `ListMembership`.
- `ListMembership`: list, user, role (owner/editor/viewer), unique on (list, user). Owners add friends directly; there is no list invite model.
- `ListItem`: list, media item, added by (set to empty if that user is deleted), added time, note. Unique on (list, media item).
- `WatchGroup`:
  - Fields: name, description, created by, created time. Its shared list is a `WatchList`, created with the group, that links back to the group through a nullable one-to-one field on the list (`WatchList.group`, deleted with the group). Keeping the link on the list side means deleting a group always deletes its shared list, including when an admin deletes the group's creator.
  - Names are unique per creator, ignoring case. Members through `GroupMembership`.
  - Named `WatchGroup` to avoid confusion with Django's built-in `auth.Group`.
- `GroupMembership`: group, user, role (admin/member), joined time. Unique on (group, user), plus a partial unique constraint that allows exactly one admin per group (verified on SQLite).
- `GroupInvite`: group, invited user, invited by, status (pending/accepted/declined), created time. A partial unique constraint allows only one pending invite per user per group.
- Status and role fields use Django `TextChoices`. Constraints use the current `condition=` form of `CheckConstraint`.
- **Deletion rules:** users can't delete their own accounts. When an admin deletes a user, the following are deleted with them: their tracked titles, friend requests, memberships, invites, owned lists, and groups they admin (with those groups' shared lists). Items they added to other people's lists stay, with "added by" emptied.
- **Length limits:** names up to 100 characters; notes and descriptions up to 200.

**Authorization and privacy rules:**
- Login is required everywhere by default (`LoginRequiredMiddleware`); only home, login, sign-up and about are marked public.
- **Activity (tracked titles, ratings, titles in common):** visible to the user themselves, and to friends when the user's setting is "Friends". With "Only me", profiles and friend cards show "This user's activity is private."
- **Group exception:** group members always see each other's status for titles on that group's shared list, regardless of privacy. Nothing else is revealed. The invite says so.
- **Profiles:** any logged-in user with the URL can open one. Non-friends see only the username, a "Send request" button and public lists.
- **Finding users:** exact username only (case-insensitive). There is no user browsing or partial search.
- **List permissions:**
  - The owner manages the list (rename, delete, add friends as members, change roles, remove members) and can't leave or transfer it.
  - Owners and editors add and remove items and write notes. Viewers only read, and viewer lists are excluded from the "Add to list" menu. Any member can leave.
  - Members of a list's group count as editors.
  - Visibility: private means members only; friends means members plus the owner's friends; public means anyone logged in. Members always keep access, even after an unfriend.
- **Group permissions:**
  - The single admin invites friends and removes members, and deletes the group instead of leaving.
  - Members view the group, edit the shared list and can leave.
  - Membership is capped at 20, counting pending invites, and checked when inviting and when accepting.
- **Unfriending** removes only the friendship. The friends-only rule applies when adding or inviting someone, not afterwards.
- Querysets are filtered by these rules, so anything a user may not see returns 404. A forbidden write returns 403.

**URLs, forms and htmx behavior:**
- Every change is a POST protected by CSRF. The CSRF token is sent with htmx requests through `hx-headers` on the page body. Logout is a POST form in the account menu.
- **Search:** the top-bar search box is a GET form pointing at the search URL.
  - Typing triggers htmx on `input changed delay:500ms` and fills the dropdown with the results fragment without changing the address bar.
  - Pressing Enter submits the form normally to the full, bookmarkable search page with paging.
  - One view serves both: the fragment for htmx requests and the full page otherwise, with `Vary: HX-Request`.
- **Status changes and list edits:** status changes and list add/remove buttons use `hx-post`. They swap the updated row (`outerHTML`), or delete the row on removal, and update counts with an out-of-band swap. Marking a title completed opens the rating picker.
- **Leaving the page:** actions that leave the page (such as deleting a list or group) use an htmx client redirect.
- **Templates:** partials use Django 6's built-in `partialdef`, so one template serves both the full page and the fragment.
- **Escaping:** TMDB text is rendered with Django auto-escaping and is never marked safe.
- **Validation messages:**
  - "That username is taken"
  - "No user with that username"
  - "You already have a list with that name"
  - "Already on this list"
  - "This group is full (20 members)"
  - the "already friends" and "request pending" notices

**TMDB usage:**
- Only the search and title detail pages call TMDB. Every other page reads local data, so it keeps working during a TMDB outage.
- **Fallbacks:** search shows "Search is unavailable right now. Try again in a minute." The detail page shows the stored title, poster and year with a "full details unavailable" note.
- **Caching:** responses are cached with Django's default local-memory cache. Search is cached for about 10 minutes, details for about 24 hours, and configuration for about 7 days.
- **Images:** image URLs are built from the configuration's secure base URL plus a size, in one template filter.
- **Anime:** the Anime tab uses discover for TV and movies with genre 16 (Animation) and origin country JP, using TMDB's default season numbering.
- **Attribution:** the TMDB logo (an official SVG, downloaded by hand) and the notice "Watchparty uses TMDB and the TMDB APIs but is not endorsed, certified, or otherwise approved by TMDB." The project is non-commercial, so TMDB's free license applies.

**Testing:**
- **Runner:** Django `TestCase` and the test client, run with `manage.py test`.
- **TMDB:** the client is mocked in every view test. The client itself is tested by mocking the HTTP call, including the timeout and 429 cases, and both TMDB fallbacks are tested.
- **htmx:** every interactive view is tested both as a normal request (full page) and with the `HX-Request` header (fragment only).
- **Permissions:** for each list and group action, test owner, editor, viewer, non-member and anonymous users.
- **Privacy:** an "Only me" friend's activity is hidden on profiles, friend cards and titles in common, but still visible in the group grid.
- **Database constraints:** each rule is tested by checking that bad rows raise `IntegrityError`:
  - self-friend;
  - a duplicate pair in either direction;
  - usernames that differ only in case;
  - duplicate list or group names per owner;
  - a second admin;
  - a duplicate list item;
  - a rating out of range.
- **Rule tests:**
  - case-insensitive login;
  - completed time set and cleared;
  - rating kept through status changes;
  - the 20-member cap with pending invites;
  - the admin can't leave;
  - unfriending keeps memberships;
  - admin user deletion cascades and empties "added by".
- **Coverage:** branch coverage is measured with coverage.py.

## Out of Scope

- Email addresses, password reset by email, email verification and social login.
- Users deleting their own accounts. Admins can delete users in the Django admin site.
- Browsing or partial searching of users, and "people you may know" suggestions.
- Bios, profile pictures and other editable profile details.
- Privacy settings per title or per group. There is one account-level setting only.
- List invitations or accept steps for list collaborators.
- Multiple group admins, admin promotion or automatic handover, and transferring list ownership.
- Inviting or adding non-friends to lists or groups.
- Episode-by-episode or season progress tracking, and TMDB episode groups / "absolute" anime ordering.
- User-entered watch dates and rewatch counts.
- Automatic retries of TMDB requests.
- Any anime API other than TMDB (AniList, Jikan, Kitsu).
- Commercial use, ads or payments.
- PostgreSQL or any database server; production deployment and hosting.
- Phone and tablet layouts; the design is desktop only.
- Real-time features (live updates pushed to other users, chat, push or email notifications).
- Activity feeds, comments, reviews longer than a rating, and recommendations.
- Object-permission libraries (django-guardian, django-rules), pytest-django, factory_boy, python-dotenv, htmx 4, and JavaScript or CSS frameworks.

## Further Notes

- Before implementation:
  - create a virtual environment for this project;
  - create a free TMDB account and get an API Read Access Token, then set it as the `TMDB_TOKEN` environment variable (on Windows: `setx TMDB_TOKEN "<token>"`, then open a new terminal);
  - download an official TMDB logo SVG.
- The custom user model, including the privacy field and the case-insensitive username rule, must exist before the first `migrate`; changing it later is expensive.
- **Open design questions from PROTOTYPE.md** (layout only, no database impact):
  - titles being watched appear both in "Continue watching" and in the first "My titles" tab;
  - the empty dashboard for a brand-new user hasn't been designed;
  - the title detail, Browse, full list and full group pages haven't been designed yet and should follow the Version A layout.
- Assumptions made during the requirements interview are listed at the end of RESEARCH.md.
- All source links and evidence for these decisions are in RESEARCH.md.
