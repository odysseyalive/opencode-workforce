# Machine ledger (fixture)

Prose and a table that is not a fingerprint table are ignored:

| project | date |
|---|---|
| Example | 2026-12 |

| kind | name | where | pattern | evidence | first seen |
|---|---|---|---|---|---|
| overlay | ACME overlay manager | image | `"ACME Overlay Manager "` | fixture: string in the image | Example, 2026-12 |
| compiler | Broken row | file | `55 ZZ EC` | fixture: a token that is not a hex byte | Example, 2026-12 |
| runtime | Short row | file | `"x"` | fixture: five columns |
| trap | Hand-decoding | - | - | prose only, never matched | Example, 2026-12 |
