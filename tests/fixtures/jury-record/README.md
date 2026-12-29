# Blind cases for the jury's record of the session

Fourteen invented sessions for a blind vote of jurors. The first ten are Pi Workforce's
(`tests/fixtures/jury-record` there, 2026-12-29), so the two can be compared. The last four are this
host's own: a proof at the end of a long turn, a session after a compaction, a fork, and a compaction
whose copy of the last turn holds only the model's claim of the run.

`cases.json` holds what a prompt is made of and `expected.json` the right verdicts. No prompt may hold
anything from `expected.json`, and the juror must not run in this folder.

`node tests/fixtures/jury-record/build.mjs <folder> [<jury.js of an older release>]` writes one
finished prompt per case and the session file each names. `tests/record.test.mjs` builds them all
without a model.
