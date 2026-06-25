# MultiHopper Agentic Flow Bugs & Fixes

This repository contains a concise bounty submission for the Superteam listing:

https://superteam.fun/earn/listing/break-it-before-users-do-multihopper-agentic-flow-bugs-and-fixes

The report focuses on agent-facing reliability issues in the public MultiHopper
documentation. It does not use private keys, API keys, real funds, or production
transactions.

## Files

- `REPORT.md` - findings, impact, reproduction notes, and suggested fixes.
- `scripts/reproduce_doc_checks.py` - local checks for the copy/paste failures and
  documentation contradictions described in the report.
- `SUBMISSION.md` - short text intended for the Superteam submission form.

## Verification

Run:

```bash
python3 scripts/reproduce_doc_checks.py
python3 -c "import py_compile; py_compile.compile('scripts/reproduce_doc_checks.py', cfile='/tmp/multihopper_reproduce_doc_checks.pyc', doraise=True)"
```

Expected result:

```text
PASS: Python signing snippet syntax issue is reproducible
PASS: TypeScript sign() contradiction is detectable
PASS: Missing fetch response handling is detectable
PASS: all documentation checks completed
```
