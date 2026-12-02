# Audit

## 2026-12-02 - v1 built

Scope: new paper. Corpus fetched and frozen (77 texts, 29 works); 124 model calls recorded (77 primary, 35 second model, 10 retest, 2 recodes of unparseable responses) plus 2 unrecorded pilot calls; recorded run `analysis`.
Verification:
  - tests: 9 unit tests pass (simulation/tests).
  - recorded run: `papers run --id analysis` PASS, inputs declared (corpus manifest, runtimes, coding manifest, spot-check).
  - numeral audit: scripts/audit_numbers.py reports every numeral token in PAPER.md inside a claim passage.
  - claims: all computation claims PASS; source claims NEEDS_REVIEW (verified: false by design).
  - build: PDF built, no missing-character warnings, all pages rendered at 80 dpi and inspected by the author.

## 2026-12-02 - revision round 1

Scope: referee findings F01-F12 (Codex gpt-6-astra). Analysis additions in run_all.py: per-medium agreement with bootstrap intervals, ICC intervals, regression R-squared beside the covariance allocation, fixed common cohort for the densest-episode comparison, stratified bootstrap interval for the within-medium correlation, named Matrix setups. No new model calls; no new data.
Verification:
  - tests: 9 pass.
  - recorded run `analysis` rerun (PASS); previous receipt archived by the tooling.
  - claims regenerated with scripts/make_claims.py; numeral audit: 255 tokens, 0 unbound.
  - references: Klauk et al. 2016 added (Crossref identity); Moretti volume/issue corrected; Sims et al. read in full.
  - build: rebuilt and every page rendered and inspected.

## 2026-12-02 - closure round 1

Scope: N02, src-labatut, N01. Prose and claim bindings only; no computed number changed, so the recorded run was not repeated. Claims regenerated (scripts/make_claims.py); numeral audit 0 unbound; Labatut and Bost preprint introduction read (p. 5). Rebuilt; all pages rendered and inspected.
