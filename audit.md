# Audit

## 2026-12-02 - v1 built

Scope: new paper. Corpus fetched and frozen (77 texts, 29 works); 124 model calls recorded (77 primary, 35 second model, 10 retest, 2 recodes of unparseable responses) plus 2 unrecorded pilot calls; recorded run `analysis`.
Verification:
  - tests: 9 unit tests pass (simulation/tests).
  - recorded run: `papers run --id analysis` PASS, inputs declared (corpus manifest, runtimes, coding manifest, spot-check).
  - numeral audit: scripts/audit_numbers.py reports every numeral token in PAPER.md inside a claim passage.
  - claims: all computation claims PASS; source claims NEEDS_REVIEW (verified: false by design).
  - build: PDF built, no missing-character warnings, all pages rendered at 80 dpi and inspected by the author.
