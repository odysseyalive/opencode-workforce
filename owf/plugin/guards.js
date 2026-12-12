// guards — the PreToolUse refusals that are portable to this host.
//
// Ported from `workforce/bin/wf-webfetch-guard` and the edit half of
// `workforce/bin/wf-dispatch-guard`. Both deny a call before it runs, through the permission
// hook, which F15/F23 measured for edit/write and P23 measured for `shell` and `webfetch`.
//
// WHAT IS NOT PORTED, and why it is not invented here: `wf-dispatch-guard`'s first half
// denies a foreground shell whose `timeout` exceeds the host default, but the permission
// event carries `action` and `resources` and not the tool input (P3 logged the keys; P23
// logged the same), so the timeout cannot be read at the only event that can refuse. That
// half waits on a measured input carrier. `wf-bash-stdin`, `wf-code-origin` and
// `wf-memory` only ADD context before or after a call; F33 and F34 measured that neither an
// instruction entry nor a tool-result mutation reaches the same turn, so their carrier is
// open as well.

export const FETCH_SERVER = "e2e-proof-mcp";

// Every configured MCP server name in one config object, from either shape the host accepts:
// `{mcp: {servers: {name: ...}}}` and `{mcp: {name: ...}}`.
export function mcpServers(config) {
  const out = [];
  if (!config || typeof config !== "object") return out;
  const mcp = config.mcp;
  if (!mcp || typeof mcp !== "object") return out;
  const servers = mcp.servers && typeof mcp.servers === "object" ? mcp.servers : mcp;
  for (const name of Object.keys(servers || {})) {
    if (servers[name] && typeof servers[name] === "object") out.push(name);
  }
  return out;
}

// Source `wf-webfetch-guard`: where `e2e-proof-mcp` is configured, a page is fetched through
// its `web_fetch`, not the host's own tool. Returns the tool name to name in the reason, or
// null to allow. The retired `playwright-mcp` name is not looked for, as in the source: no
// grant names it, so allowing the host tool there gives nobody a page.
export function fetchDenied(configs) {
  for (const config of configs || []) {
    if (mcpServers(config).indexOf(FETCH_SERVER) !== -1) {
      return "mcp__" + FETCH_SERVER + "__web_fetch";
    }
  }
  return null;
}

// Source `wf-webfetch-guard`'s reason, said in one sentence the model can act on.
export function fetchReason(server, where) {
  const tool = "mcp__" + server + "__web_fetch";
  return server + " is configured on this host (" + where + "), so pages are fetched with `" +
    tool + "`, which applies the exfiltration guards the host's own fetch skips. Call `" +
    tool + "` with the same url. If that tool is not among your tools, report it as a " +
    "tooling limit and do not retry the host's fetch.";
}
