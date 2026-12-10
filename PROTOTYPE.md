# Prototype: Watchparty Dashboard

**Date:** 2026-12-10
**File:** `prototypes/dashboard.html`, a throwaway standalone prototype and not production code.
**Question it answers:** *Which of three structurally different dashboard layouts should set Watchparty's UI convention (navigation, page shell, density, and where each feature lives)?*

## Chosen direction: Version A, "Control Room"

**Decided 2026-12-10 by the project owner.** Version A becomes Watchparty's UI convention. Later pages should copy its:

- **Page shell:** a fixed left sidebar holding the brand, the six navigation links with pending-count badges, and the account menu at the bottom. The main content area has a top bar with the search box and primary actions ("+ New list", "+ New group").
- **Search:** a dropdown of results under the top-bar search box, so search works from any page without leaving it.
- **Layout and density:** content in bordered cards on a grid, with compact tables for lists of titles (small poster, title, year and type, status, rating, actions).
- **Pending items:** friend requests and group invites appear at the top of their own sections (Friends, Watch groups), not in a combined inbox.
- **Accent color:** violet (`#8b6cff`), used with the dark theme and the status colors.

Versions B and C stay in the file for reference only.

## How to open it

Double-click `prototypes/dashboard.html`. It opens in any desktop browser with no server or install needed. You need an internet connection only to load the poster images.

- Switch versions with the yellow **PROTOTYPE** bar at the bottom (‹ ›) or with the **← / →** keys. The last version you viewed is remembered.
- `dashboard.html#A`, `#B` or `#C` opens a specific version directly.
- **State** shows the in-memory data and the last 10 actions. **Reset** restores the sample data. Reloading the page also resets everything.

## What was created

One HTML file containing three dashboard versions. All three use the same sample data and the same interactions.

| Version | Name | Structure |
|---|---|---|
| **A** | Control Room | Left sidebar navigation. A dense 3-column grid of cards: a "Continue watching" poster strip, a "My titles" table with status tabs, a "Recently completed" sidebar card, then Friends, Collaborative lists and a full-width Watch groups card. Search is a dropdown under the top bar. |
| **B** | Marquee | Streaming-service style. A top bar with pill-shaped navigation links. A large banner for the title you're watching now, with a blurred poster background. Every section is a horizontal row of posters: continue watching, recently completed, friend cards with poster stacks, list cards with poster collages, and large group cards. Search opens a full-width results panel. |
| **C** | Ledger | One calm reading column with serif headings, plus a sticky right sidebar. Sections are plain rows. Friend requests and group invites are collected in a sidebar **Inbox** instead of inside their sections. The sidebar also has an "On this page" index and summary counts. Search results appear directly below the search box. |

**Sample data:** 33 real titles (14 movies and 19 TV series, 12 of them anime), with real posters from TMDB's public image server. The user, friends, lists and groups are fictional. The TMDB key was used only once, from the command line, to look up poster paths. **No API key is stored in the prototype or anywhere in the repo.**

### Working interactions (in memory; they stand in for the planned htmx requests)

- **Live search.** Results appear after a 500 ms pause, or immediately on Enter. A spinner shows while waiting, there's a "No titles match" message, and accents are ignored when matching ("shogun" finds *Shōgun*). This mirrors the `input changed delay:500ms, keyup[key=='Enter']` trigger in RESEARCH.md.
- **Status changes.** Click any status pill to choose Watching, Planned, Completed or Dropped, or Stop tracking. The title moves between sections in place. Marking a title **Completed** opens the 1–10 rating picker automatically, and the rating can be changed later.
- **Add to list.** The menu offers only lists where you're the owner or an editor, plus your groups' shared lists. Adding a title already on a list is reported as a duplicate. Item counts update right away.
- **Lists expand** to show their items with who added each one and any notes. Owners and editors can remove items; viewers see "read only."
- **Friend requests and group invites:** Accept or Decline. Accepting a friend adds a new friend card; joining a group adds the group and its shared list. The red badges in the navigation update.
- **Group cards expand** to a member-by-title grid. **Your column is read from your own tracking**, so changing a status anywhere updates the grid.
- **Stubs:** navigation links highlight and show which page they would open. The account menu has a **Log out** item marked as a POST request. The "+ New list" and "+ New group" buttons are also stubs.

### How it was checked

- **Screenshots:** headless Chrome at 1440 px wide, for each version.
- **Automated checks:** an automated pass ran 23 checks on each version. All interactions above passed in A, B and C, and all poster images loaded (0 broken).
  - The only failure was a mistake in one check's text matching: menu headings are styled in capitals, so the check looked for "Rate" while the browser reported "RATE".
  - The next check proved the rating menu had opened: it clicked a rating inside that menu, and that click passed.

## Decisions made before building

These came from the grill-me interview on 2026-12-10:

1. The requirements are the PRD (`prd/entertainment-tracker.md`) and RESEARCH.md.
2. Build three structurally different versions with a switcher.
3. Dark theme.
4. Real TMDB posters, linked from `image.tmdb.org`. The API key is used only at build time.
5. Desktop only (designed at 1280 px and wider).
6. Key interactions faked in the browser, with nothing saved.
7. Friends section: friend cards showing what each friend is watching now plus the number of titles in common, with pending requests at the top.
8. "Continue watching" and "Recently completed" first, then personal status tabs. **All** named lists, shared or not, live in the lists section.
9. Watch groups: compact cards that expand in place to a member-by-title grid, with invites above them.
10. Navigation: **Home · Browse · My Titles · Lists · Friends · Groups**. Search is always in the header, About is in the footer, Logout is in the account menu, and badges show pending requests and invites.
11. The app is named **Watchparty**.

## Design decisions the prototype helped establish

These hold in all three versions, so they're settled whichever layout is chosen:

- **Navigation:** six top-level destinations. Badges for pending friend requests and group invites fit cleanly in all three layouts.
- **Status as a colored pill everywhere:** Watching is blue, Planned gray, Completed green and Dropped red. Clicking the pill is the single way to change status, the same everywhere. A pill with a dashed border labeled "+ Track" marks titles you aren't tracking.
- **Every title display needs three small pieces:** a type tag (Movie, TV or Anime; anime gets a pink tag), a status pill, and an "add to list" action. These became the shared building blocks, and should become Django template partials.
- **Ratings appear only on completed titles**, as a ★ badge that opens a 1–10 picker. Prompting for a rating right after marking a title Completed felt natural.
- **The group grid works as dots, not text.** Colored dots with a legend fit 5–6 members comfortably. Full status words in every cell would not fit.
- **Viewer-only lists must look different.** They hide the remove buttons, say "read only," and don't appear in the "Add to list" menu.
- **Group shared lists are kept apart from Collaborative lists.** They appear only inside their group, but you can still add titles to them from the "Add to list" menu.
- **Posters carry the visual design.** Even version C, which uses the fewest images, needs small poster thumbnails to tell titles apart. The real app must store `poster_path` on `MediaItem`, which is already planned.
- **TMDB credit:** the footer notice plus a logo works in every layout without competing with the Watchparty brand.

## Remaining design questions

Choosing Version A settled four of the original ten questions:

- **Which version?** Version A (see "Chosen direction").
- **Where pending items go:** inside their own sections.
- **How search results appear:** a dropdown under the top bar.
- **Accent color:** violet.

B's banner artwork question no longer applies.

Still open:

1. *(Resolved: Version A.)*
2. **Can friends see each other's tracking?** The friends section and the group grid both show other users' statuses. The PRD never says whether a user's `WatchEntry` rows are visible to friends, or whether there's a privacy setting. This needs a decision before the models are built.
3. *(Resolved: inside their own sections, as in A.)*
4. **Duplicate "Watching" content.** "Continue watching" and the "My titles" tab both start on Watching, so the same titles appear twice on first load. Should the tabs default to Planned, or should the dashboard drop the tabs and link to the My Titles page?
5. *(Resolved: dropdown under the top bar.)* Still to decide: whether the dropdown and the full `/search` page share one view and template, as the htmx plan in RESEARCH.md assumes.
6. **What does a brand-new user see?** No empty dashboard was prototyped: zero titles, friends, lists and groups. New users see this first.
7. **Group grid limits.** What happens with more than about 6 members or a long shared list: scrolling, a cap, or only the first N items?
8. *(No longer applies: B's banner isn't used.)*
9. *(Resolved: violet.)*
10. **Other pages are not designed yet:** title detail, Browse with All/Movies/TV/Anime tabs, the full list page and the full group page. They should use Version A's sidebar shell and card/table style.

## Follow-ups

- **TMDB logo:** themoviedb.org/about/logos-attribution blocks automated downloads, so the footer uses a styled "TMDB" placeholder. Download an official SVG by hand for the real app.
- **TMDB credentials:** the key shared during this session is the v3 API key. RESEARCH.md recommends the API Read Access Token, which is on the same TMDB settings page. Either one goes in the `TMDB_TOKEN` environment variable, never in code. Because the key appeared in a chat transcript, regenerating it is optional but sensible.
- The chosen direction (Version A) is recorded above. Keep `prototypes/` as a visual reference while building the real templates; it is not part of the app.
