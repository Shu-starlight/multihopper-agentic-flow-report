# MultiHopper Agentic Flow Bugs & Fixes

## Summary

I reviewed the public MultiHopper API introduction, quickstart, and agentic
integration guide from the perspective of an autonomous agent trying to build a
safe transfer workflow. I found three agent-facing issues that can cause
copy/paste failures, incorrect signing behavior, or brittle recovery handling
before an integration reaches real users.

Scope reviewed:

- Superteam listing: https://superteam.fun/earn/listing/break-it-before-users-do-multihopper-agentic-flow-bugs-and-fixes
- Agentic integration guide: https://dev-docs.multihopper.com/guides/agentic-integration
- API introduction: https://dev-docs.multihopper.com/api-reference/introduction
- Quickstart: https://dev-docs.multihopper.com/quickstart

I did not use real funds, production transfers, private keys, or API keys. The
included reproduction script validates the documentation-level issues locally.

## Finding 1: TypeScript signing example conflicts with the agent signing rules

Severity: Medium

The TypeScript signing helper in the agentic integration guide deserializes a
VersionedTransaction and calls:

```ts
tx.sign([keypair]);
```

Later in the same guide, the agent context says that for `keeperFundingTx`,
`routeInitTxs`, and `sessionInitTxs`, the agent must add its signature to the
correct slot and must not call `sign()` or replace all signatures because the
server has pre-signed ephemeral keys.

This is especially risky for agentic integrations because the page explicitly
encourages copying the context into an agent prompt. An agent can read two
different instructions from the same source:

- Code path: call `VersionedTransaction.sign([keypair])`.
- Agent rule: do not call `sign()`; preserve server partial signatures.

Impact:

- Agents may generate integrations that do not preserve server partial
  signatures for route/session transactions.
- The implementation guidance is ambiguous at the exact point where signing
  safety matters most.
- A user may only discover the issue after broadcast or after a resume path,
  which is harder to debug than a pre-flight documentation check.

Reproduction:

1. Open the agentic integration guide.
2. Compare the TypeScript `signVersioned` helper with the "Signing rules" block
   in the agent context.
3. Run `python3 scripts/reproduce_doc_checks.py` to detect the contradiction in
   the extracted snippets.

Suggested fix:

Replace the TypeScript helper with a slot-preserving version, or add a very
explicit note explaining why the current helper is safe for these exact
transactions. The safest documentation shape is to align the TypeScript example
with the Python example's stated behavior:

```ts
function signVersionedPreservingSlots(base64Tx: string, keypair: Keypair): string {
  const tx = VersionedTransaction.deserialize(Buffer.from(base64Tx, "base64"));
  const messageBytes = tx.message.serialize();
  const ourSignature = nacl.sign.detached(messageBytes, keypair.secretKey);
  const signerIndex = tx.message.staticAccountKeys.findIndex(k => k.equals(keypair.publicKey));

  if (signerIndex < 0) {
    throw new Error("sourceOwner public key is not a signer in this transaction");
  }

  const signatures = tx.signatures.slice();
  signatures[signerIndex] = Buffer.from(ourSignature);
  const signed = new VersionedTransaction(tx.message);
  signed.signatures = signatures;
  return Buffer.from(signed.serialize()).toString("base64");
}
```

Note: the exact signing payload should be verified against the currently
supported `@solana/web3.js` version before publishing. The core documentation
fix is to avoid giving agents a helper that contradicts the later signing rule.

## Finding 2: Python signing snippet contains invalid syntax

Severity: Low to Medium

The Python `sign_versioned` example includes this line:

```py
msg_bytes = bytes([0x 80]) + bytes(tx.message)
```

`0x 80` is invalid Python syntax because of the space inside the hex literal.
This prevents the example from running at all.

Impact:

- Python-based agents or backend scripts fail before reaching a test transfer.
- Automated coding agents tend to copy snippets literally; this creates a
  deterministic build failure.
- The syntax failure can mask the more important signing-slot behavior being
  demonstrated by the snippet.

Reproduction:

```bash
python3 scripts/reproduce_doc_checks.py
```

The script compiles a minimal snippet containing the documented line and confirms
that Python raises a `SyntaxError`.

Suggested fix:

Use a valid version prefix expression and, ideally, a helper from `solders` if
available for the supported version:

```py
msg_bytes = bytes([0x80]) + bytes(tx.message)
```

If `solders.message.to_bytes_versioned(tx.message)` is available in the pinned
dependency range, that is clearer and less error-prone:

```py
from solders.message import to_bytes_versioned

msg_bytes = to_bytes_versioned(tx.message)
```

## Finding 3: Full autonomous loop examples parse JSON without checking API errors

Severity: Low to Medium

The API introduction says all POST mutations require `Idempotency-Key`, errors
include structured `MH_XXX` codes, and rate limits return `MH_004` with a
`Retry-After` header. However, the full TypeScript autonomous loop repeatedly
uses:

```ts
fetch(...).then(r => r.json())
```

and the `confirmBroadcast` helper does not inspect `r.ok` at all.

Impact:

- On `MH_001`, `MH_004`, `MH_070`, `MH_071`, `MH_039`, or other structured
  failures, an agent can keep executing with an error payload as if it were a
  successful transfer object.
- `const id = transfer.id` can become `undefined`, leading to follow-up calls to
  `/transfers/undefined/...`.
- Rate-limit recovery misses `Retry-After`, so an agent can retry too quickly
  and make the failure worse.
- Final `confirmBroadcast` can silently fail in the sample because its response
  is ignored.

Reproduction:

1. Open the API introduction and confirm that structured `MH_XXX` errors and
   rate-limit headers are part of the public API contract.
2. Open the full autonomous loop in the agentic guide.
3. Run `python3 scripts/reproduce_doc_checks.py` to detect the missing `r.ok`
   or `response.ok` handling in the extracted loop snippet.

Suggested fix:

Add a small API wrapper to the guide and use it everywhere in the autonomous
loop:

```ts
async function mhFetch<T>(path: string, init: RequestInit): Promise<T> {
  const response = await fetch(`${API_BASE}${path}`, init);
  const payload = await response.json().catch(() => ({}));

  if (!response.ok) {
    const retryAfter = response.headers.get("Retry-After");
    const code = payload?.code ?? "UNKNOWN";
    const message = payload?.message ?? response.statusText;
    throw new Error(
      `MultiHopper API error ${response.status} ${code}: ${message}` +
      (retryAfter ? `; retry after ${retryAfter}s` : "")
    );
  }

  return payload as T;
}
```

Then use typed calls such as:

```ts
const transfer = await mhFetch<{ id: number }>(`/api/v1/transfers`, {
  method: "POST",
  headers: { ...headers, "Idempotency-Key": crypto.randomUUID() },
  body: JSON.stringify(params),
});
```

This keeps the example agent-safe without changing the API.

## Additional note: quickstart and agentic flow should cross-link strongly

Severity: Informational

The quickstart now shows the keeper-funding-first flow in the overview, which is
good. Step 4 still presents a single collected-signature confirmation example.
That is fine for a compact quickstart, but agent builders can benefit from a
short warning near Step 4:

> For autonomous or resumable integrations, call confirm-broadcast immediately
> after `keeperFundingTx` before broadcasting the remaining transactions. See
> Agentic Integration.

This reduces the chance that an agent follows only the quickstart and misses the
two-call safety pattern.

## Recommended patch checklist

1. Replace or clarify the TypeScript `signVersioned` helper so it does not
   contradict the later "Do NOT call sign()" rule.
2. Fix the Python hex literal typo in `sign_versioned`.
3. Add a documented `mhFetch` wrapper that checks `response.ok`, surfaces
   `MH_XXX` codes, and respects `Retry-After`.
4. Add a one-line agentic-flow warning to Quickstart Step 4.

## Why this matters for the bounty

The bounty asks for bugs and fixes in agentic flows before users encounter them.
These issues sit directly in the code path an agent will copy: signing,
broadcast confirmation, resume handling, and structured API errors. Fixing them
should reduce failed first integrations and prevent unsafe agent-generated
signing code from spreading.
