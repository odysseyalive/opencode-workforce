// guards — the PreToolUse refusals that are portable to this host.
//
// Ported from `workforce/bin/wf-webfetch-guard` and the edit half of
// `workforce/bin/wf-dispatch-guard`. Both deny a call before it runs, through the permission
// hook, which F15/F23 measured for edit/write and P23 measured for `shell` and `webfetch`.
//
// `wf-dispatch-guard` is `precall.js`. This file only advises, although F48 has since measured
// that an error thrown in `execute.before` does stop a fetch: refusing it would leave a session
// that cannot reach the MCP tool with no way to read a page, and that has not been measured.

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
