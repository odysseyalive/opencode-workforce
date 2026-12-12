# Changes

One file per release, named for the version: `changes/<version>.md`. A release note answers
three questions, in that order:

1. **What changed for the person using it.** Behaviour, in their words, not the file list.
2. **What it cost.** Anything that adds a model call, a wait, or a stored file.
3. **What was measured.** The probe or test that says the change is real, and what it found.

The file is written when the version is cut, by `bin/owf release`, and a missing file is
created as a stub with the version, the date and the last suite result. Editing the stub is
expected; leaving the stub as the note is not.

This convention is the upstream's (`claude-workforce/changes/`), kept because the reason it
exists has not changed: a changelog written from memory at the end of a run records what the
author remembered, which is the part they already knew.
