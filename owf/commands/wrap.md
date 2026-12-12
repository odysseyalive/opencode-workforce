---
description: Roll the session's commits into one version, writing the update information from the commits themselves
---

Cut one release for the work this session did. The note is derived from the commit
subjects, so nothing is authored twice; the two prose sections are yours to fill from
what the session actually measured.

Do this in order, and stop at any step that reports a problem.

**Use the source dispatcher inside a checkout.** `bin/owf` has the git history the census
reads; the installed `owf` on PATH does not, and will report `0 commits` and a placeholder
note. Resolve it once and use it throughout:

```bash
OWF=bin/owf; [ -x "$OWF" ] || OWF=owf
```

1. **Census, before proposing anything.** Run:

   ```bash
   "$OWF" release --review --bump patch
   ```

   Report the version it would produce, the commit count since the last `VERSION` change,
   the working-tree state, and the subjects it lists. `--review` writes nothing.

2. **Ask one question, with the recommendation first.** Which bump is this: `patch` (a
   fix, no new surface), `minor` (new behaviour, nothing removed), or `major` (something
   a reader of the old version would have to change)? Recommend one and say why in the
   same sentence. Do not decide it silently: a version number is a promise to the reader.

3. **Write the release** with the answer:

   ```bash
   "$OWF" release --bump <patch|minor|major>
   ```

   That writes `VERSION`, creates `changes/<version>.md` from the commit subjects, and
   updates `RESUME.md`'s version line and date. A note that already exists is kept, never
   rewritten.

4. **Fill the two sections that commits cannot supply.** Open `changes/<version>.md` and
   replace the italic placeholders under `## What it cost` and `## What was measured` with
   what this session actually saw: any added model call, wait or stored file, and the
   probe or test that proves the change. If a row has nothing to say, delete the
   placeholder line rather than leaving it.

5. **Run the suites and report each result, not a summary.** `bash tests/run.sh`,
   `node --test tests/*.test.mjs`, and `python3 tools/audit_mutations.py` (one test file per
   PORTED mechanism, the release-time check that a test kills its mechanism rather than merely
   naming it). A red suite or a surviving mutation means the release is not cut: fix or revert
   before step 3, not after.

6. **Report what a reader gets:** the version, the note's first two bullets, the suite
   results, and anything the release deliberately does not include.

Never push, never tag, never edit a shell profile. Those are the user's gestures, and the
release command leaves them alone.
