#!/usr/bin/env python3
"""Local checks for the MultiHopper agentic-flow documentation report."""

from __future__ import annotations

import ast
import re
import sys


PYTHON_SIGNING_SNIPPET = """
def sign_versioned(base64_tx, keypair):
    tx = VersionedTransaction.from_bytes(base64.b64decode(base64_tx))
    msg_bytes = bytes([0x 80]) + bytes(tx.message)
    our_sig = keypair.sign_message(msg_bytes)
    return our_sig
"""


TYPESCRIPT_SIGNING_SNIPPET = """
function signVersioned(base64Tx: string, keypair: Keypair): string {
  const tx = VersionedTransaction.deserialize(Buffer.from(base64Tx, "base64"));
  tx.sign([keypair]);
  return Buffer.from(tx.serialize()).toString("base64");
}
"""


AGENT_SIGNING_RULES = """
- keeperFundingTx, routeInitTxs, sessionInitTxs -> VersionedTransaction (v0)
  Add your signature to the correct slot in the existing signatures array.
  Do NOT call sign() or replace all signatures -- server has pre-signed ephemeral keys.
"""


AUTONOMOUS_LOOP_SNIPPET = """
const transfer = await fetch(`${API_BASE}/api/v1/transfers`, {
  method: "POST",
  headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
  body: JSON.stringify(params),
}).then(r => r.json());
const id = transfer.id;

const confirmBroadcast = async (body: Record<string, unknown>) => {
  await fetch(`${API_BASE}/api/v1/transfers/${id}/confirm-broadcast`, {
    method: "POST",
    headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
    body: JSON.stringify(body),
  });
};
"""


def check_python_syntax_issue() -> None:
    try:
        ast.parse(PYTHON_SIGNING_SNIPPET)
    except SyntaxError:
        print("PASS: Python signing snippet syntax issue is reproducible")
        return
    raise AssertionError("expected the documented Python snippet to raise SyntaxError")


def check_typescript_signing_contradiction() -> None:
    snippet_calls_sign = bool(re.search(r"\btx\.sign\s*\(", TYPESCRIPT_SIGNING_SNIPPET))
    rules_forbid_sign = "do not call sign()" in AGENT_SIGNING_RULES.lower()

    if snippet_calls_sign and rules_forbid_sign:
        print("PASS: TypeScript sign() contradiction is detectable")
        return
    raise AssertionError("expected TS snippet to call sign() while agent rules forbid it")


def check_missing_fetch_response_handling() -> None:
    parses_json = ".then(r => r.json())" in AUTONOMOUS_LOOP_SNIPPET
    checks_ok = "r.ok" in AUTONOMOUS_LOOP_SNIPPET or "response.ok" in AUTONOMOUS_LOOP_SNIPPET
    captures_retry_after = "Retry-After" in AUTONOMOUS_LOOP_SNIPPET

    if parses_json and not checks_ok and not captures_retry_after:
        print("PASS: Missing fetch response handling is detectable")
        return
    raise AssertionError("expected autonomous loop snippet to omit response.ok handling")


def main() -> int:
    checks = [
        check_python_syntax_issue,
        check_typescript_signing_contradiction,
        check_missing_fetch_response_handling,
    ]

    for check in checks:
        check()

    print("PASS: all documentation checks completed")
    return 0


if __name__ == "__main__":
    sys.exit(main())
