# work-list — putting outside work on the checklist

A handoff, a plan, a tracker, a job folder and a user message all become rows on the same
list. This page is the procedure for the first four: how a skill that has just read a pile of
open work puts it where the user can see it and the session cannot forget it.

## Where the list is

The turn is given one checklist file, named in the context line that starts `Asks checklist
for this message:`. It lives at:

    <project>/.opencode/workforce/asks/<session>.<issue>.json

`<issue>` is the id of the issue this message opened (`i12`), or `carry` for a message that
opened none. Every message the user types opens one, however short; injected text and an
`agent-say` "(no reply)" notice do not. The plugin writes the file before the turn, with `items` empty and the carried
rows in place, and absorbs whatever the session writes back.

## The shape

```json
{
  "version": 1,
  "issue": "i12",
  "prompt": "the user's words",
  "title": "a few words",
  "items": [
    {"ask": "one separate ask", "status": "open"},
    {"ask": "one that is finished", "status": "done"},
    {"ask": "one loaded from a handoff", "status": "open", "from": "handoff-<stamp>#<id>"}
  ],
  "carried": [{"issue": "i9", "ask": "an earlier open row", "status": "open"}]
}
```

- `items` is the work: one row per separate ask, in the order it should be worked.
- `carried` is earlier work the plugin put there, from this session's own issues only; do not
  copy it into `items`, and do not edit a row that belongs to another issue. Another session's
  work is never carried or shown: the user withdrew that in 2026-12-13, because a session
  working another session's list is how two writers end up on one tree.
- `title` is a few words, for the list header.
- `from` says where a loaded row came from. Leave it as it is: it is how a second load knows the row.
- A shell command may write the file too; the list is shown after it like after any other write.
- Statuses: `open`; a finished row is `done`, or `answered` when the work was answering a
  question; a withdrawn row is `dropped`; an open-ended instruction with no finish condition is
  `standing`; a row whose next step is a fact the project cannot measure is `blocked`, and it
  keeps its reason in the row so the list shows why it waits.
- Two kinds of row wait for the user. `held`: he told you to wait with it (see below).
  `waiting: user`: you asked him something; set the row to `open` when he has answered. The plugin
  orders neither. It reads `on hold` and `not yet` as `held`, and `decision` as `waiting: user`.
  A word it does not know counts as `open`, and so does `waiting` alone: a row that waits for an agent
  or a build is picked up again.

## A held row

"Wait with the deploy until I say go" makes the deploy a row with the status `held`. The plugin never
plans it, orders it or counts it as open: not at the end of a turn, after a later message, when an
agent hands back or after a restart. It stays on the list as `held (type "go" to start it)`.

You free it, not the plugin: set the row to `open` when the user says go for it or orders it again. For
a row of an earlier message, do that under `carried`. A bare "go" is for every held row, unless it answers
a question of yours or is for other work. A question, "thanks", "not yet", another agent's message, a
finished agent or a continuation leaves the row held.

A held row that is done or that he withdrew is marked as such at any time. An older checklist file that
still says `open` does not free a row, nor does a rewrite that leaves its old `open` as it was. A handoff keeps the hold when its entry names the row in
`replaces`: `owf handoff render` writes `held` with his words on the entry, and `load` makes it a held row again.

## What closes a request

Only the user or the session closes a request the user typed. A message the session never split
into rows stays on the list as `tracked`, comes back under `carried`, and is closed by giving that
carried row a finished word; any other word (`standing`, `blocked`) makes it a row of the session's
own. The next prompt names a message whose turn ended with nothing written about it, once; it never
holds a turn open. The same holds for a message another session sent. Only an order is retired by
itself: in the session of an agent, the parent's earlier order that was never split into rows closes
when a later order has been worked. The record keeps every open issue and trims closed ones past
forty.

## Adding a block of work

Read the file, append the rows, and write the whole file back in one tool call:

1. Read `<path>`.
2. For each open entry, append `{"ask": "<the entry, in one line>", "status": "open"}`.
   A file appends: a row it does not name stays on the issue, so new work never replaces work
   that is still open (2026-12-13).
3. Write the file back with the same `issue`, `prompt`, `title`, and `carried`.
4. Do not rewrite from an older copy: another tool call may have written the file since. Read
   immediately before writing.

**One row per entry, never one row for the block.** `continue the handoff`, `work the plan` and
`resume the job` are not asks: they name no entry, so the list cannot say what is next, nothing
can be ticked off, and a continuation message has no row to point at. The rows are the source
file's own entries, in its order. A handoff, a plan and a job folder state those entries as
bullets; an entry that cannot be worked as written is still a row, phrased as the question it
raises rather than folded into the block.

The write is the trigger: the plugin absorbs the rows onto the issue and shows the list on the
next request of the turn. A rewrite that drops `carried` is repaired by the plugin, but the
repair is a symptom, not the plan.

### Handoffs

`handoff` § Pick up step 4: `owf handoff load` copies the handoff's `items.json` onto the list, one
row per entry, so nothing is left to split. A handoff without that file is split by hand: each
separate thing under `## Stopped at handoff`, `## Open items` and `## Waiting on the user` becomes
one row, and a bullet that bundles four things becomes four. An entry that starts with an issue id (`i7 …`) is already on `carried`,
so it is not added again. A folder held by another session stays with that session. The
handoff's `next:` line is not a row of its own; it is what its first entry turns into.

**Pickup and update are different acts.** Starting from a handoff (the session start names one,
or the user says to continue it) makes the work list the handoff's representative: its entries
become the rows, the handoff is marked consumed, and it is retired once those rows are done, by
folding it into the next handoff or deleting the folder. Updating a handoff the user names, or
one this session wrote and left open, rewrites that folder in place and keeps its `created:`
line; it does not seed a second list. In both cases the list is the live record, and a handoff
with no row left has nothing to carry.

### Plans and trackers

`blueprint` § Resume step 3 and its "How to run" line: the current section's open steps become
rows, in order, stopping at any human gate before it. A human gate is a row too; do not start
the step behind it until the row is answered.

### Job folders

`working-files`: when a job folder is resumed, its `JOB.md` `## Open items` become rows the
same way. When the work finishes, mark the rows done before the folder is deleted, so the list
never points at a deleted job.

## Working the list

- Work the rows in order. Update the status in the file as each one finishes, so the list the
  user sees is true.
- **A row being worked says `working` and stays on the list.** Only a closed row (done,
  answered, dropped) leaves it (user direction, 2026-12-13): a disappearing row reads as
  dropped work, and the list is the confirmation of what is in hand.
- **The row's `status` is the display.** The renderer prints every non-closed row, one per
  line, with the label the status and any running agent give it; the reply relays that output
  as it stands. The behaviour lives in the data and the renderer, not in a paragraph a later
  session has to remember.
- A finished row is dropped from the list: once its status is written, the plugin absorbs it
  into the issue record and rewrites the file without it. The record keeps the finished row
  for the close-out; the list shows what is left. Do not print a finished row again.
- The plugin continues the turn while session-written rows are open. The only stop is a
  question that presents the user with a choice. A running agent does not stop it: the rows it holds
  (shown as `working (<agent>)`) are passed over, and the next row nobody holds is taken. When only
  held rows are left the turn ends, and the agent's report starts the next one. An order with no
  `Issue:` line holds every row of the issue it is linked to, so name the rows it is for,
  or write `items none` for a helper that works on no row. The continuation cap (25 per user turn) does not
  stop it either: it sends one message that presents the choice to continue or stop.
- A row that cannot close must be marked `standing`, `blocked`, `held` or `dropped`; leaving it `open` is what
  keeps the turn alive.
