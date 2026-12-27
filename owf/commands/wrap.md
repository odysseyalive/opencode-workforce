---
description: Commit the session's work, roll it into one version, then push it and publish the release
---

Cut one release for the work this session did, and put it online. The note is derived from the commit
subjects, so nothing is authored twice; the two prose sections are yours to fill from
what the session actually measured.

Do this in order, and stop at any step that reports a problem.

**Use the source dispatcher inside a checkout.** `bin/owf` has the git history the census
reads; the installed `owf` on PATH does not, and will report `0 commits` and a placeholder
note. Resolve it once and use it throughout:

```bash
OWF=bin/owf; [ -x "$OWF" ] || OWF=owf
```

1. **Commit what is finished.** Run `git status --short` and read the diff. Commit the work this
   session finished, in commits that each say what changed. A file you did not change, or work that
   is half done, is named to the user and not swept in. A file that looks like a secret stops the
   wrap. Go on only when the tree is clean or the user has said what stays out.

2. **Census, before proposing anything.** Run:

   ```bash
   "$OWF" release --review --bump patch
   ```

   Report the version it would produce, the commit count since the last `VERSION` change,
   the working-tree state, and the subjects it lists. `--review` writes nothing. With no commit
   since the last version there is nothing to release: say so and stop.

3. **Run the suites and report each result, not a summary.** `bash tests/run.sh`,
   `node --test tests/*.test.mjs`, and `python3 tools/audit_mutations.py` (one test file per
   PORTED mechanism, the release-time check that a test kills its mechanism rather than merely
   naming it). A red suite or a surviving mutation stops the wrap: nothing is written or pushed.

4. **Ask one question, with the recommendation first.** Which bump is this: `patch` (a
   fix, no new surface), `minor` (new behaviour, nothing removed), or `major` (something
   a reader of the old version would have to change)? Recommend one and say why in the
   same sentence. Say in the question that the answer also pushes the branch and publishes the
   release for anyone to see, and offer "commit only, do not publish" as a choice. Do not decide
   it silently: a version number is a promise to the reader.

5. **Write the release** with the answer:

   ```bash
   "$OWF" release --bump <patch|minor|major>
   ```

   That writes `VERSION` and creates `changes/<version>.md` from the commit subjects. A note
   that already exists is kept, never rewritten.

6. **Fill the two sections that commits cannot supply.** Open `changes/<version>.md` and
   replace the italic placeholders under `## What it cost` and `## What was measured` with
   what this session actually saw: any added model call, wait or stored file, and the
   probe or test that proves the change. If a row has nothing to say, delete the
   placeholder line rather than leaving it. The repository is public: no name of another
   project, client or session goes in the note. Then commit both files, and only them:

   ```bash
   V=$(cat VERSION); git add VERSION "changes/$V.md" && git commit -m "release $V"
   ```

7. **Publish it.** Skip this step when the user chose to commit only. The tag is the bare version,
   as `0.6.0` is. Run these one at a time and stop at the first that fails:

   ```bash
   V=$(cat VERSION)
   git fetch origin && git status -sb | head -1     # "behind" stops here: someone else pushed
   git tag -a "$V" -m "release $V"
   git push origin HEAD "$V"
   gh release create "$V" --verify-tag --title "$V" --notes-file "changes/$V.md"
   ```

   Never force a push and never move a tag that is already online: a mistake there is fixed by the
   next version. When the push is refused for a key or a login, give the user the exact commands
   left to run, and do not look for another way in.

8. **Check it, then report what a reader gets.** `gh release view "$V" --json url,tagName` names the
   release, and `git status -sb | head -1` shows nothing ahead. Report the version, the release
   link, the note's first two bullets, the suite results, and anything the release deliberately
   does not include. A step that did not run is said to have not run.

Never edit a shell profile.
