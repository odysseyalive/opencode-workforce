---
name: app-demo
description: Build an interactive product demo someone CLICKS THROUGH, a live, clickable mock-up or prototype of an app or program, written as one self-contained HTML file that opens in a browser, that looks and works exactly like the proposed app. Its building blocks (a presentation header holding only the app's identity and a Demo control (full width or phone, colour scheme, data states); every control that works the app (menu, back, title, actions, filters) inside the app's own design; a grouped menu tray that slides in within the app; one design language on every screen; light and dark as designed states of the app, switched from inside it) come with a check each and a working multi-screen starter template on `shared-artifact`'s tokens and dark-mode floor. Use when asked to mock up, prototype or demo a program, or to show what an app would look and feel like. Not for a report, brief, proposal or any page people READ about the app; that is `shared-artifact`.
---

# App Demo

The style for a shareable page that IS a program rather than a page about one. Requested
2026-12-15 (issue i1, relayed from the slp-pad session) for a demo of a "Lead Pad" app, and built
up from Francis's reviews of the demos made with it (issues i4 to i8). In his words, these are
"the basic building blocks of this skill". Every demo is built on all ten, and each block's check
sits beside it. Step 5 runs every check.

## The building blocks

**0. The principle.** In Francis's words, "this artifact should be a working demo of the
interface. It should look and function exactly like the proposed app." It must look, operate and
feel like the app people will be using. Every block below follows from it.
*Check:* click through every screen as its user would: if anything you click does nothing, or a
screen reads as a page about the app rather than the app, block 0 is broken.

**1. No external nav.** There is no permanent side menu, and nothing that works the app sits
outside it. A left tray, if the app wants one, opens from a hamburger in the app, and the tray is
also where screens not built yet are tucked away, in a "Coming soon" group.
*Check:* look around the app: if a menu, side nav, link or caption sits anywhere outside it, or a
screen the tray names is missing from it, block 1 is broken.

**2. Grouped menu.** "Menu items should be logically arranged with subcategories for easy
identification of the features needed." The tray groups items by what a user is looking for (for a
lead app: Leads, Admin, Settings), never as one flat list.
*Check:* open the tray: if its items are one flat list, or a feature sits under a group whose name
would not lead you to it, block 2 is broken.

**3. One presentation.** "The presentation has to be consistent throughout, no matter what's
described as the client's design preferences." Every screen, Home first, is built from the app's
own theme and decoration: the same surfaces, type, header and ornament. A notepad app's Home is on
the notepad, never generic dashboard cards. The client's preferences shape that one language; they
never become a second look for one screen.
*Check:* look at Home beside the list and a record: if they do not look like one app, block 3 is
broken.

**4. Nav aids designed in.** "Forethought needs to be given to navigation aids and they need to be
logically embedded into the app's UI, not external features." Back and up are a back arrow in place
of the hamburger in the app's own header, or the toolbar or tabs the real app would have, designed
in from the start. Never a link outside the app, like a "← Back to the pad" floating above the pad.
*Check:* open a record and come back: if the way back is anything but the app's own back arrow, or
a toolbar or tab the real app would have, block 4 is broken.

**5. Presentation header and view switch.** "There needs to be a feature in the header to present
the app to utilize the full width of the page, and a mobile select to present the app on a mobile
device." Of the presentation header and its Demo dropdown, Francis said: "I like the header, I like
the dropdown explanation where you can also toggle the color scheme and phone / desktop view. That
can stay where it is." The presentation header runs across the top of the page and holds only the
app's identity and the Demo control, in the warn colour so nobody takes it for a feature. The Demo
control opens on Show as (Full width, Phone), Colour scheme, the data states (sample, empty,
loading, error) and Reset. On a real phone Show as is hidden.
*Check:* switch Show as to Phone and back: if the app does not move into the phone frame and then
fill the page under the presentation header again, or the Demo control lacks Show as, Colour
scheme, the data states or Reset, block 5 is broken.

**6. The header is page chrome.** In Francis's words, "the header is not a functional part of the
app and shouldn't be displayed as such. The header should stay in the header, not associated with
the app controls."
The presentation header (the app's identity and the Demo control) is page chrome, never app
chrome. In every view it stays at the top of the page, in the same place with the same look. In
Phone the phone frame holds only the app: a status bar, then the app's own header. On a real phone
(a narrow viewport) it is a slim bar, visibly distinct from the app's header under it.
*Check:* switch to Phone: if the brand or Demo control appears inside the phone frame, or the
header's band is empty, the block is broken.

**7. Every control in the app.** "Every functional part of the app should be in the app." "I just
want all of the controls and functional parts of the app presentation to be part of the app." The
hamburger, the back arrow, the screen title, primary actions like "+ Add a lead", filters, the user
or account: each lives inside the app's own design element where the real app would put it (for a
legal-pad app, the pad's own header strip), never in the presentation header.
*Check:* look at the presentation header: if it holds any control that works the app (menu, back,
actions), block 7 is broken.

**8. Light and dark are an app feature.** "The light/dark schema needs to be a functional part of
the app, not a background item." Light and dark are two designed presentations of the app itself,
in its own design language: a legal pad at night is a dark pad with its own rules, margin and ink,
not a yellow pad on a dark page. Every app surface, strip, card, chip, dialog and tray changes, and
the page behind it follows. The app has its own light/dark control where the real app would put
it (Settings > Appearance, or a toggle in its own header or tray), and it works. The Demo control's
Colour scheme is a presenter's shortcut to that same setting: one state, two entry points, each
showing the other's choice.
*Check:* switch to dark: if any app surface keeps its light colours, or only the page background
changed, the rule is broken.

**9. Overlays behave as on a device.** "When hitting the hamburger bar, I want the slide to be a
part of the app, not the header. Meaning the hamburger bar reacts in the app as it would on a real
device." Menus, trays, drawers, sheets, dialogs, scrims and their animations open inside the app's
own bounds (the app at full width, the phone's screen in the frame), from the app's edge, exactly
as on a device. Nothing the app opens covers or moves the presentation header or reaches outside
the app; a dialog is the app's own, never the browser's top layer.
*Check:* open the tray and every dialog: if it covers the presentation header or anything outside
the app, block 9 is broken.

## Interface

| Row | Contract |
|---|---|
| `Invoke` | `/app-demo`, or by name, when the user's newest request asks for a clickable mock-up, prototype or demo of a program. No hook on this host names it. |
| `Returns` | One self-contained HTML page: a presentation header (the app's identity and the Demo control) over a working app with at least a home screen, a list, a detail and a form, plus its absolute path and how to open it. This host has no publish tool, so nothing is put online. |
| `Fails` | It ships no script of its own, and no hook on this host checks the page. A page missing an item of `shared-artifact`'s floor (§ The floor below) is written all the same, so step 5 checks the floor by hand. |

## Which skill

| The page | Skill |
|---|---|
| someone CLICKS THROUGH: screens, navigation, sample records, buttons that do something | this one |
| someone READS: a report, brief, proposal, review, status page, or a write-up about an app | `shared-artifact` |

A demo and a write-up of the same app are two pages. Never fold the write-up into the demo as a
long screen of prose, and never turn the demo into a binder of screenshots.

## Steps

1. **Decide where the file goes.** Where the user names, or else the project's own folder for
   documents or prototypes. It is the deliverable, so never the scratchpad.
2. **Read `references/demo-style.md`.** How the template meets each building block: the
   presentation header, the app's own header, the tray, the design language and its dark values,
   the in-app overlays, the screens every demo has, the states, the sample-data rules.
3. **Start from `references/template.html`.** It is a working demo that already meets every
   block. Copy it, replace every CAPITALISED placeholder and the sample records, rename the
   screens and the tray groups to the program's own, restyle its design-language rules and its
   app colours (light and dark) to the program's look, and add screens by adding one function, one
   `SCREENS` row and one `MENU` row each. Keep the `wf-playbook` meta: it is what says this
   page is a demo to a later session, and to a host that publishes it.
4. **Write one self-contained HTML file.** No build step, no external script, no external CSS
   beyond the fonts. State lives in memory. Save it in the browser only when the user asked for a
   demo that remembers what people do in it.
5. **Click through it and run every block's check.** Open it with a browser tool when the session
   has one. Many refuse a `file://` address, so serve the folder on localhost for the check and
   stop the server after. With no browser tool, say which checks nobody ran. At full width and in
   the phone frame, in light and in dark: open the tray and every group in it, one record end to
   end and back with the header's arrow, the form with an error and then a save, the confirm
   dialog, each demo state, and the appearance setting from both its entry points. Then run the
   checks under § The building blocks, 0 to 9, one by one. A screen nobody opened is a claim, and so is a block nobody checked.
6. **Hand over the file.** Give its absolute path, say that it opens in any browser with a double
   click and can be sent as an attachment or put on any web host, and that the data in it is
   sample data. Never say it was published.

## The floor

The same seven items as `shared-artifact` § The floor, checked by you: colour tokens,
a `prefers-color-scheme: dark` block, that block's `:root:not([data-theme="light"])` guard, the
forced-dark block, a body background, a non-empty title, and a viewport meta, which this page
always needs because it is a whole document with its own `<head>`. The template meets all of them.
Nothing from the briefing binder is asked of a demo: no contents rail, no section chips, no
masthead.

## Grounding

- [references/demo-style.md](references/demo-style.md): the recipe, block by block, for the
  presentation header, the app's header, the tray, the design language and its dark values, the
  in-app overlays, screens, states, sample data, sharing hygiene
- [references/template.html](references/template.html): the working starter demo
- `shared-artifact`'s `references/house-style.md` § Tokens: the palette and the dark-mode
  contract this skill reuses unchanged
