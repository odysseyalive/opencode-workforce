<!-- app-demo-ref-version: 3 -->

# Style for an interactive product demo

The recipe behind `template.html`, block by block. `SKILL.md` § The building blocks holds the ten
blocks in Francis's words and the check beside each. This file holds how the template meets them.
The test for every line below is block 0: the demo looks, operates and feels exactly like the app
people will be using.

## The page: a presentation header over the app (blocks 0, 5, 6, 7)

| Part | What it is | Block |
|---|---|---|
| presentation header | across the top of the page: the app's identity (mark and name) and the Demo control at its end, nothing else | 5, 6, 7 |
| stage | the page under the presentation header: the app fills it at full width; in Phone it is a plain backdrop behind the phone frame | 5 |
| app | one frame, `container: app / inline-size`, filling the stage, its screen scrolling inside it | 0 |
| the app's header | one per screen, the app's own: hamburger or back arrow, the screen's title and a line under it, the screen's actions | 4, 7 |
| tray, dialog, toasts | everything the app opens, positioned inside the app | 1, 2, 9 |
| screen | one `main` region, replaced on every navigation and focused | 3 |

Nothing else goes on the page. No permanent side nav, no tab bar the real app would not have, no
caption, no link above or beside the app (block 1).

The presentation header is not the app. It never holds a control that works the app: no
hamburger, no back arrow, no screen title, no action, no filter, no account (block 7). Those are
in the app's header, which is part of the app's design language (block 3): for a legal-pad app,
the pad's own top strip. The app's header is a `<header>` inside `.app` whose title, sub-line and
actions `render()` fills from what the screen returns (`{ title, sub, actions, body }`), so a
screen never draws a second header of its own. At phone width an action keeps its icon and its
`aria-label` and drops its visible label.

## The tray (blocks 1, 2, 9)

The `MENU` constant at the top of the script, one row per group: a label in the program's words
and its items. Group by what a user is looking for (Leads, Admin, Settings), never a flat list of
every screen. Home sits first, without a label. Screens the demo does not build go in a last group,
"Coming soon": each says it is not built yet when tapped, so the menu shows the whole app without
pretending.

The tray slides in from the app's left edge, inside the app: `position: absolute` in `.app`,
which clips it, with a scrim over the app alone. At full width it opens under the presentation
header, never over it; in the phone frame it stays on the phone's screen. The current screen's item
carries `aria-current="page"`. Opening the tray moves focus to its close button and makes the
app's header and screen inert; Tab and Shift+Tab wrap inside it; closing it returns focus to the
hamburger. The presentation header is never made inert: it stays clickable while the tray is
open, and Tab leaves the presenter's Demo control alone once focus is in it. Moving to another
screen (a tray link, the browser's Back) closes the tray.

## Navigation (block 4)

A top-level screen (one in the tray) shows the hamburger. A child screen (a record's detail, the
form) shows a back arrow in its place, labelled "Back to <parent>", and the header's title names
the screen. The back arrow goes UP to the parent, not back through history, so it works the same
in every host. The `SCREENS` row's fourth cell is that parent. If the real app has a toolbar or
tabs, build them into the app's header or the screen the way it would; a link floating outside
the app is never the answer.

## The design language (block 3)

Every screen, Home included, is built from the parts under `THE APP'S DESIGN LANGUAGE` in the
template's style: the app's header, the sheet (a surface with a head strip and a body), rows,
chips, pills. Restyle those rules to the program's own look and every screen follows. Home uses
the list's own rows and chips, carrying counts; it never brings in dashboard cards that appear
nowhere else. A screen that seems to need a look of its own is the sign the look belongs in the
shared rules instead.

## Light and dark (block 8)

Light and dark are two designed states of the app, not a dark page around a light app. Three
layers, so the dark-mode floor holds and the app still has a look of its own:

1. **The shared tokens and both dark blocks** at the top of the style, `shared-artifact`'s,
   byte for byte (`shared-artifact` `references/house-style.md` § Tokens). One palette for every
   page this project publishes. A program with brand colours replaces the VALUES and keeps the
   token NAMES and both dark blocks.
2. **The app's own colours**, declared on `.app` in the design-language block: the colours its
   look needs beyond the tokens (the template's header strip and its button; a legal pad's yellow,
   its blue rules, its red margin line, its ink). Right after, the SAME names are restated for
   dark in two blocks scoped to the app, mirroring the token blocks: one under
   `@media (prefers-color-scheme: dark)` with `:root:not([data-theme="light"]) .app`, one under
   `:root[data-theme="dark"] .app`. A legal pad at night is a dark pad, with its own rules, margin
   and ink, never a yellow pad on a dark page.
3. **Every rule uses a token or an app colour**, never a literal. Inline SVG icons use
   `stroke="currentColor"` on a coloured parent. A literal light colour on any surface is the one
   way a surface stays light in dark.

The app's own control is Preferences > Appearance (Match this device, Light, Dark), in the tray
under Settings. The Demo control's Colour scheme (Device, Light, Dark) drives the same setting: one
`scheme` state, set by `setScheme()`, which updates the page's `data-theme`, the Demo buttons'
`aria-pressed` and the Preferences radios together, so each entry point shows the other's choice.
"Match this device" restores what the host set, if anything, and otherwise follows the system.

## In-app overlays (block 9)

Everything the app opens is the app's and stays in it: the tray and its scrim, the confirm
dialog, the toasts. Each is positioned `absolute` inside `.app`, never `fixed` and never in the
browser's top layer, and `.app` is its own stacking context (`isolation: isolate`), so none can
cover the presentation header or the Demo menu that drops down over the app, or reach past the
phone's screen.
The confirm dialog is therefore NOT a `<dialog>` opened with `showModal()`: that top layer covers
the whole page. It is a `role="dialog"` panel with `aria-modal="true"` in a backdrop that covers
the app alone. Opening it makes the app's header, screen, tray and toasts inert and focuses its
first button. Tab and Shift+Tab wrap through everything focusable in it, and a click on its text
focuses the panel itself (`tabindex="-1"`), so focus never drops behind it. Esc, Cancel or a tap
on the backdrop closes it and returns focus to the control that opened it. Anything that redraws
the screen under it (a Demo action, the browser's Back, a new screen) closes it too, and focus
then goes to the screen, because the control that opened it is gone. The delete it confirms looks
the record up by id at that moment, never holding the record from when it asked, so a Reset in
between cannot delete a different record. Toasts sit at the bottom right of the app, across its
width at phone width, and leave on their own after a few seconds.

## The Demo control (blocks 5, 6)

At the end of the presentation header, in the warn colours. Its label is the badge,
`Demo · sample data` (`Demo` on a real phone). It opens on:

| Group | Choices |
|---|---|
| Show as | Full width, Phone: the app fills the page under the presentation header, or sits in a 390 x 844 phone frame centred under it |
| Colour scheme | Device, Light, Dark: a shortcut to the app's own Appearance setting (block 8) |
| Data | Sample data, Empty, Loading, Error |
| | Reset sample data |

The presentation header is page chrome, never app chrome (block 6). In Phone it stays at the top
of the page, full width, in the same place with the same look as at full width; the phone frame
under it holds only the app: a status bar (`.statusbar`, drawn only in the frame, on the app's
header colour), then the app's own header. Its brand and Demo control never appear inside the
frame. On a real phone (the viewport at 760px or under) the frame and its status bar are never
drawn, Show as is hidden, and the presentation header is a slim 40px bar on the page background,
a different surface from the app's header strip under it, while the app fills the width.

## Phone width

The app answers to its own width through `@container app (max-width: 760px)`, not the viewport's,
so the phone frame shows the real phone layout on a desktop screen: the header's actions drop
their labels, the detail stacks to one column, toasts span the width. The tray is the same tray.
`.app` declares `grid-template-columns: minmax(0, 1fr)`; without it the column grows to the
header's unwrapped title and the app's content runs off the right edge at 390px. A
`@media (max-width: 760px)` block removes the frame on a real phone and stretches the app to the
page's width.

## The router

In-memory, mirrored to the URL hash with `history.pushState` inside a `try`. The page may be shown
in a sandboxed frame, and a host that refuses history must still navigate. Links carry `data-go` and
an `href="#/…"`; one delegated click handler reads `data-go`, and `popstate` makes the browser's
back button work where the host allows it. A route the table does not know lands on home. The
first render does not take focus, because a sandboxed host may forbid focus without a tap.

## The screens every demo has

1. **Home.** A greeting and the date in the app's header with the main action, the counts a user
   checks first as chips that open the filtered list, and the newest few records, all on the app's
   own sheets.
2. **List.** Its count under the header's title, the new-record action in the header, search and
   filter chips in the first sheet's head, rows with an avatar or icon, a title, one line of
   detail and a status pill. A row opens its detail.
3. **Detail.** The record's name in the header with its status, its fields, its history, and the
   actions a user takes on it (change a status, delete behind the confirm dialog).
4. **Form.** Create a record: required fields marked, inline errors on submit, a short saving
   pause, a success toast, then the new record's detail.

The template adds a Team screen under Admin and a Preferences screen under Settings (Appearance
and Notifications) to show the groups at work. Replace Team with the program's own, keep an
Appearance setting wherever the real app keeps it, and rename every screen to the program's words:
"Leads", "Jobs", "Quotes", never "Items".

## States, on demand

A demo is shown to people, so the presenter needs every state without staging it. The Data group
of the Demo control switches the data, and Reset restores the sample. Each data screen shows:

| State | Shows |
|---|---|
| empty | what will appear here and a button to add the first one |
| loading | skeleton rows the shape of real ones |
| error | what failed in a sentence and a retry that goes through loading |
| success | a toast after every change, with Undo on a delete |

The record detail honours loading and error like the list: skeleton rows, or the error and its
retry, never a record's fields while the data is "not loaded". Search typed during loading or
error keeps the state's line under the title. A filter chip or a status change redraws the
screen and gives focus back to the chip or the select that made it. Undo puts a deleted record
back only if its id is not there again (a Reset restored it).
## Sample data

- **Plausible and fictional.** Real-looking names, places, amounts and dates in the program's own
  domain, and no real customer, employee or address. The file can be opened by anyone it is sent to.
- **Enough to feel used.** Six to twelve records across every status, a few with notes and history.
- **In one place.** The `APP`, `STATUSES`, `SAMPLE`, `TEAM` and `MENU` constants at the top of the
  script, so the next session can reshape the demo without reading the screens.
- **In memory only.** A reload restores the sample. The Demo control says it is sample data.

## Safe markup

Every value the viewer can type, and every sample value, reaches `innerHTML` through `esc()`. The
app header's title and sub-line are set with `textContent`; its actions are built by `action()`
and `pill()`, which escape. Toasts are built with `textContent`. A screen added later follows the
same rule: a demo that runs a viewer's typed text as markup is a shared page that runs anyone's
markup.

## Sharing hygiene

`shared-artifact` `references/house-style.md` § Sharing hygiene applies, except its line about the
Share menu, because there is no link here: a two-to-four word title (the template's is "APP NAME
demo"), no credentials, no `mailto:` or `tel:` links. The reply gives the file's absolute path.
