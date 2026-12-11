---
name: build-as-you-go
description: A playbook for building one shareable page piece by piece in a live dialogue with a principal, republishing on the same link after every change. Use when asked to "build this with me piece by piece", "walk through it live", "keep it on the same link" or "build as you go", when building a bid, a proposal or a design doc with mock-ups as a page, or when someone wants to shape a design in real time into a page they can later share, built from their own documents. Also use whenever a page carries `<meta name="wf-playbook" content="build-as-you-go">`, including a page picked up from a handoff. Covers the turn loop, the order the page grows in, research briefs, privacy, and the checks before each publish. The page's look comes from the shared-artifact skill.
---

# Build as you go

One page, built in a live dialogue. The principal is the person who decides what the page says and
who sees it. They walk through it while it grows, often with a client in mind. The page starts as
one diagram and grows into a linked reference document, one change per turn, on one link.

Load the `shared-artifact` skill first. Its house style, template, publish steps and floor apply to
every version. This playbook is the loop around them.

The page names its playbook: version 1 carries `<meta name="wf-playbook" content="build-as-you-go">`
after its `<title>`. On every publish of a page carrying it, `wf-artifact-style` tells the session
to load this skill, so a session that picks the page up later follows the same process whatever
the user calls the work.

## Before the first version

- Collect the source documents, the sharing rule (private unless the principal says otherwise), and
  the terms that must never reach the shareable page: program names, agreement names, regulated
  detail, internal prices. Write the terms one per line to `terms.txt`.
- Keep the page in a folder of its own, where the principal wants the source kept. The folder is
  also the rebuild kit, enough to rebuild the same page on another account:

  ```
  <page>.html, img/   the page and the figures cropped from their documents
  research/           every research report, saved as it lands (NN-<topic>.md)
  REFERENCES.md       the page's References section as Markdown, one "## REF-NN <principle>"
                      heading per entry, rewritten whenever the section changes
  README.md           what the page is, the source documents and where they live, the steps
                      to publish it again from this folder on another account, and a
                      "## Draft history" with one line per draft: its number, date and change
  *.draftN.bak        a copy of each file as it stood in draft N, made before draft N+1
                      changes it, one per file per draft
  ```

  Only the page and `img/` are published. Keep `terms.txt` outside the folder: the terms list
  holds the very names it guards, so it must never be served or published. Research goes in
  this folder's `research/` and never in a job folder: a job folder is deleted when the job
  ends and is not part of the kit, so research kept there is lost to the next account.
- Once the page has more than about 20 questions, keep them in a `qa.json` in the folder and
  build the page and `REFERENCES.md` from one data source with a build script. Recommended,
  not required: past that size, hand edits to entries, markers and counts drift apart.
- Decide now whether to build inline or hand the build to an agent. Inline keeps the live context.
  In the main session, workforce denies the first file change of a turn that spawned no agent,
  once; the retry is allowed, so retry rather than change course mid-turn.

## The loop

1. **Diagram first.** Version 1 is one diagram of the piece under discussion, with no write-ups, no
   code and no demo. It is the thing everyone talks over. A demo puts invented or client data on
   display, so leave it out unless asked.
2. **One change per turn, on the same link.** Republish the same `file_path`, which keeps the URL,
   with a version label such as "Draft 3: questions moved to the end". Never open a second
   artifact for the same page. The masthead reads "Draft N" and the date. Before the change, copy
   each file it touches to `<file>.draftN.bak`; after it, add the draft's line to the README's
   Draft history. A backup per draft is what lets the principal say "go back to Draft 3".
3. **Open every reply with "What changed"**, in a few lines. The principal is reading along.
4. **Confirmation is the walk-through.** Publish, report, and let the next instruction confirm or
   redirect. Never stop to ask whether to go on. Ask with a chooser only for a decision that is the
   principal's own and cannot be undone, such as sharing the page.
5. **The newest instruction wins.** When it contradicts an earlier one, replace the old content
   instead of keeping both, and say in one line what was replaced.

## How the page grows

Research runs ahead of the build (§ Research), but a piece's section is built only when the
principal asks for it. Add each stage when the principal asks for it, in this order:

1. An overview diagram of the whole system, as one standard plan with no site names. Every part is
   shown and marked built first, next or later.
2. A zoom diagram of the first piece.
3. Numbered major sections (01, 02): one per overview box in build order, plus References and
   Questions and answers. Each box carries a number chip matching its section. Draw each box as
   a `<g>` holding its `rect` and its text, which the checks rely on.
4. Numbered subsections under every major section (4.1, 4.2). A built piece's subsections each
   have what it does, "From their materials" (document and page), "New versus their plan" with
   PLAN and NEW tags, the references it draws on, and the markers of its questions. References
   group their entries by topic; Questions and answers group theirs by the section they affect.
5. A short stub for each piece not yet asked for: what it is, a "not yet fleshed out" chip, and
   the references its research has found so far.
6. Links everywhere. Each overview box is an `<a href="#id">` to its section or stub, and each
   zoom box to its subsection. Each section has a "Back to the chart" link. Every reference
   citation and question marker links to its entry, and each entry links back to the parts that
   cite it or that it affects.
7. A contents rail listing every major section with its subsections indented under it: 04, then
   4.1 and 4.2.

**References.** Numbered entries, `id="ref-01"` shown as REF-01, each with the principle, what it
is, why it exists, and its source as a link. The prefix is always REF, never R, so a page code such
as R1 is never mistaken for a reference. Every source a research report turns up goes in, whether
or not the page applies it. Each part of the page cites the entries it draws on, as
`<a href="#ref-03">REF-03</a>`.

**Questions and answers.** One entry per question, `id="q-07" data-status="open"` shown as Q-07,
with its status: open, answered, decided or dropped. A settled question says who settled it, when,
and from where (a call, an email, a research report). Each part a question affects carries a
marker, `<a class="qm" href="#q-07">? Q-07</a>` while it is open and `✓ Q-07` once settled; change
the marker in the same edit as the status. The class is always `qm`, so the checker reads every
marker: one page used another name, and its marker check passed on 185 markers it never read. At the top of the section, filter buttons by status
and a count per status, both from one small script so the counts cannot drift. With JavaScript
off every question shows.

**Use their own images.** Crop figures from the client's documents (`pdftoppm -png -r 150`, then
an image crop), cite document and page under each, and ship them in the publish call's `files` map.

## Research

Research comes first, so the page is built from real-world examples and not from concept alone.
Brief each piece as it appears on the overview. Brief an open question too when it is important
enough not to wait for the client: it blocks a design choice, or the principal says so. Give each
brief to its own background agent, read-only, and keep building:

```
Question: <one question>   (answers Q-NN, when it does)
Read first: <the documents and sites to start from>
Fetch every URL you cite and drop any that does not load.
Lead with your recommendation, then the evidence, in under <N> words.
For each source: the principle, what it is, why it exists, and its URL.
Edit nothing. Report only.
```

If the session has a `web-search` or `deep-research` skill, name it in the brief as the method.
When a report lands:

1. Save it to `research/` in the page folder, never to a job folder.
2. Add every source to References and rewrite `REFERENCES.md`.
3. Fold what applies into its section or stub, citing the entries, republish, and open the reply
   with the recommendation.
4. If it answers a question, the question records its own answer: status answered, "answered by
   research", the date, the report file and the entries it cites, plus "confirm with client" when
   the answer is a recommendation rather than a fact. Its markers turn to ✓.

Mark interpretive or unverified points on the page and name who must confirm them.

## Privacy

- The page stays private. Never share it or change who can see it; that is the principal's call.
- Anything the client must not see goes on a separate private notes page.
- Before every publish, `grep -rinwFf terms.txt <page folder>` must print nothing. That covers
  the page and the whole rebuild kit. The `-w` matches whole words only: without it a short term
  such as PLAT hits `grid-template` and `platform` on a clean page, and a check that always
  prints something trains its reader to skip it.
- Before the first share, have an agent that did not build the page check every factual claim
  against the source documents, and fix what it finds. The builder misses its own invented facts.

## Checks before every publish

First the checker this skill ships. It needs only Python, no browser, and covers the page and
its whole folder:

```bash
C="${XDG_CONFIG_HOME:-$HOME/.config}/opencode/skills/build-as-you-go/scripts/check.py"; [ -f "$C" ] || C="${OWF_PROJECT_DIR:-$PWD}/.opencode/skills/build-as-you-go/scripts/check.py"
python3 -I "$C" <page folder>/<page>.html <terms.txt>
```

It checks that tags balance and ids are unique; every `href="#x"` has an `id="x"`; questions are
`q-NN` and references `ref-NN`; every Q-NN and REF-NN on the page has its entry; every reference
entry has a source link; every question has a status; every marker has class `qm` and reads `?`
exactly when its question is open; `REFERENCES.md` lists the same entries as the page; the
README has a Draft history; no terms
list is inside the folder; and no term appears anywhere in the folder, as a whole word in any
case. It exits 1 on any failure; fix each `FAIL` line before going on.

Then the browser pass, for what only a rendered page shows. Serve the page locally, in the
background, because the browser tools refuse `file://`:

```bash
timeout 240 python3 -I -m http.server <port> --bind 127.0.0.1 --directory <page folder>
```

A refused first navigation means the server was still starting; retry once. Then, with
e2e-proof-mcp's browser tools or whatever browser automation the session has:

1. SVG text sits inside its box and inside the diagram.
2. The page has no horizontal overflow.
3. Every image has `naturalWidth > 0`, and none uses `loading="lazy"`, which leaves blanks in a
   full-page screenshot.
4. Several in-page links, clicked, land on their target. Wait about 3 s before reading the
   position, because a long smooth scroll is slow.
5. One desktop screenshot, plus one at 390 px when the layout changed.

Checks 1 to 3 run as one `browser_evaluate` call. Clicking the links and taking the screenshots
are separate steps:

```js
() => { const bad = [], de = document.documentElement;
  if (de.scrollWidth > innerWidth) bad.push(`overflow ${de.scrollWidth}>${innerWidth}`);
  for (const i of document.images) { if (!i.naturalWidth) bad.push(`image ${i.src}`); if (i.loading === 'lazy') bad.push(`lazy ${i.src}`); }
  for (const t of document.querySelectorAll('svg text')) { const r = t.getBoundingClientRect(), o = (t.closest('g')?.querySelector('rect') || t.ownerSVGElement).getBoundingClientRect();
    if (r.left < o.left - 1 || r.right > o.right + 1 || r.top < o.top - 1 || r.bottom > o.bottom + 1) bad.push(`text out of box: ${t.textContent.slice(0, 40)}`); }
  return bad.length ? bad : 'clean'; }
```

Then publish the page with `img/` in the `files` map, stop the server, and delete the screenshots
and snapshots.

## Pitfalls

- A regex shifting `x="…"` coordinates also matches `rx="…"` and turns boxes into ovals. Match
  `\bx="`.
- The local server sends no charset, so `·`, `–`, `↑` and `✓` show garbled there. The published
  page is fine; leave the page alone.
