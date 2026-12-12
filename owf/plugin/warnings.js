// warnings — the advisory lines the port can still deliver mid-turn.
//
// Source `wf-bash-stdin`: a heredoc or an input redirect is run with stdin on a socket that
// never closes, so anything reading stdin hangs. The source warns BEFORE the call. F35's
// context carrier is the only measured mid-turn channel (F33, F34), and it fires on the next
// request, so this port names the call that just ran and the form to add next time. It never
// changes the command: the source measured that a hook-changed input makes the host refuse
// every later call in the same response.

export const STDIN_HINT =
  " Add `</dev/null` to the command, or start it with `exec </dev/null`, and do not leave " +
  "the shell open.";

// True when a command holds `<` with no `</dev/null` anywhere in it.
export function needsStdinFix(command) {
  const text = String(command || "");
  return text.indexOf("<") !== -1 && text.indexOf("</dev/null") === -1;
}

export function stdinWarning(command) {
  if (!needsStdinFix(command)) return "";
  return "That shell call used `<` without `</dev/null`. A heredoc or an input redirect is " +
    "run with stdin on a socket that never closes, so a reader can hang." + STDIN_HINT;
}
