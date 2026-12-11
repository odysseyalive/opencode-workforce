---
name: timezone
description: Set the time zone OpenCode shows times in — the "done 7:55 PM" at the end of a turn, and the clock every command it runs sees. Use when the user asks to change, pick, set, fix or clear their time zone, or says the times shown are wrong (a remote server on UTC is the usual cause). Writes one key, TZ, into the background service's environment.
---

# Time zone

OpenCode prints the time a turn finished in the zone of the process that served it. On a machine
whose clock is UTC, that is UTC. The background service owns those timestamps, so the zone is one
key in that service's environment: `TZ`.

There is no settings file with an `env` block to edit here, and nothing to merge: the host exposes
one command for the key and persists it itself.

**`opencode service set` restarts the background service.** Measured 2026-12-11 on this machine: a
`service set env` call interrupted the running session's tool call. Tell the user before you run
it, and expect the current turn to be interrupted if the service is in use.

## Steps

1. **Show.** Read the key and the machine's own zone, and compare:

   ```bash
   opencode service get env | grep -o '"TZ":"[^"]*"' || echo "TZ: unset"
   date +%Z; date +%z
   ```

   If the key is unset and the machine's zone is already the zone the user wants, say so and stop.
   A needless key is a second copy of a fact that already lives in the system.

2. **Ask once.** One `question` call, header `Time zone`, question *Which time zone should
   OpenCode show times in?* Offer the machine's zone first, labelled `(current)`, and say in the
   question body that any IANA zone name is accepted (`America/New_York`, `Europe/Berlin`) and that
   **none** removes the key.

3. **Apply.** Set the key, then read it back:

   ```bash
   opencode service set env TZ America/New_York
   opencode service get env
   ```

   The flag order in `opencode service set` (`<key> <value> [<env-value>]`) is documented, not
   measured for the `env` key specifically: a 2026-12-11 attempt was interrupted by the restart it
   caused and its value did not survive. **If `set` reports an error, quote it verbatim and stop.**
   Do not hand-edit a service config file, and do not fall back to a second mechanism.

   For **none**, remove the key with `opencode service unset env TZ`.

4. **Report the receipt.** Quote the output of `opencode service get env` after the change and the
   output of `date +%Z`, not a summary of them. Say plainly that the new zone applies to turns
   served after the restart, and that a command run inside a turn inherits the service's
   environment.

## What it changes

One key, `TZ`, in the background service's environment (`opencode service get env`). It reaches
every project on the machine and every command a turn runs. Removing it leaves the rest of the
service configuration untouched.

## Why this is not the Claude Code mechanism

Claude Code's version wrote `env.TZ` into a settings file through a span parser, because that file
also holds permissions and hooks and had to keep every other byte. OpenCode's service configuration
is the host's own store, written by the host's own command. Porting the span parser here would
create a second writer for one key, which is exactly the defect this project refuses
(`owf/provenance.md` § What is deliberately not imported). `workforce/skills/timezone/bin/wf-timezone`
does not ship.
