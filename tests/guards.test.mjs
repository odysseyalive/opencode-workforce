// The portable guard decisions (8.6). The defect: a page fetched through the host's tool
// skips the exfiltration guards the configured MCP fetch applies.

import test from "node:test";
import assert from "node:assert/strict";

import { fetchDenied, fetchReason, mcpServers } from "../owf/plugin/guards.js";

test("both config shapes name their MCP servers", () => {
  assert.deepEqual(mcpServers({ mcp: { servers: { "e2e-proof-mcp": {} } } }),
                   ["e2e-proof-mcp"]);
  assert.deepEqual(mcpServers({ mcp: { "e2e-proof-mcp": {} } }), ["e2e-proof-mcp"]);
  assert.deepEqual(mcpServers({}), []);
  assert.deepEqual(mcpServers(null), []);
});

test("a configured e2e-proof-mcp denies the host fetch and names its tool", () => {
  const target = fetchDenied([{ mcp: { servers: { "e2e-proof-mcp": {} } } }]);
  assert.equal(target, "mcp__e2e-proof-mcp__web_fetch");
  assert.match(fetchReason("e2e-proof-mcp", "opencode.json"),
               /mcp__e2e-proof-mcp__web_fetch/);
});

test("without the server there is no deny, and the retired name does not count", () => {
  assert.equal(fetchDenied([{ mcp: { servers: { "playwright-mcp": {} } } }]), null);
  assert.equal(fetchDenied([]), null);
  assert.equal(fetchDenied([{}]), null);
});
