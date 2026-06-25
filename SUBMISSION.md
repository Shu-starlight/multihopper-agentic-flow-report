# Superteam Submission Draft

Submission link:

https://github.com/Shu-starlight/multihopper-agentic-flow-report

Short description:

I reviewed the MultiHopper agentic integration path and found three
agent-facing documentation bugs that can break or weaken autonomous
integrations before real users see them:

1. The TypeScript `VersionedTransaction` signing helper calls `tx.sign()`, while
   the later agent rules explicitly say not to call `sign()` because server
   partial signatures must be preserved.
2. The Python signing snippet contains invalid syntax, `0x 80`, so a copy/paste
   implementation fails immediately.
3. The full autonomous TypeScript loop parses API responses with
   `fetch(...).then(r => r.json())` and does not check `response.ok`,
   structured `MH_XXX` error codes, or `Retry-After`, making agent retries and
   recovery brittle.

The report includes impact, reproduction notes, and suggested fixes. I did not
use real funds, production transfers, private keys, or API keys. A small local
reproduction script validates the doc-level issues:

```bash
python3 scripts/reproduce_doc_checks.py
python3 -c "import py_compile; py_compile.compile('scripts/reproduce_doc_checks.py', cfile='/tmp/multihopper_reproduce_doc_checks.pyc', doraise=True)"
```

Report:

https://github.com/Shu-starlight/multihopper-agentic-flow-report/blob/main/REPORT.md
