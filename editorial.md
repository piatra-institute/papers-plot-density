# Editorial record

Status: author's record for v1; independent review pending.

## Contribution and reader

For readers who compare stories by "how much happens", the paper defines plot density and closure precisely, builds a reliable model-based coding instrument on public plot summaries, and shows that summary-based density largely measures the summary's word budget. Confidence: high for the reliability and length results on this corpus; moderate for the null density-closure result (small within-medium samples).

## Material worth preserving

The "Ozymandias" opening (three Wikipedia texts of one episode, three event counts); the identity n/T = (n/W)(W/T) and its variance decomposition; the medium confound in the density-closure test; the Neo/Trinity quotient with the count of joint events.

## Reverse outline

1. A summary is a measuring instrument: states the problem with a concrete case and the design.
2. Narratives as graphs and categories: fixes events, dependencies, questions as functors, density and closure; says where the categorical vocabulary is idle.
3. Prior work: locates the paper against embedding-based speed, event annotation, turning points, character networks and erotetic closure; states the novelty.
4. Data and coding: corpus, sources, coders, spot-check.
5. Results: reliability; length elasticity; per-minute density decomposition; source stability; density versus closure with the medium confound.
6. Neo/Trinity: added question and quotient cost.
7. What the measurements support: conclusion and three limits.

## Strongest rival

Summary-based measures measure summarizers. The paper accepts most of this: within-work elasticity of about one half and the per-minute decomposition show that the summary budget dominates. What survives is events per summary word as a partly stable quantity across English revisions and a reliable coding procedure that transfers to screenplays and full texts.

## Decisions and remaining checks

- Dark S3E7 has no English Wikipedia plot text; the English analysis uses 29 works.
- The Attack on Titan runtime was set by reading the series infobox (23 minutes for seasons 3-4) after automatic parsing mixed season values.
- Two unparseable model responses were kept and recoded once.
- Source claims rest on abstracts; full texts not read.
- Same-family coders (two Claude models): cross-family or human coding remains to be done.

## Revision round 1 (referee: Codex gpt-6-astra)

| Finding | Severity | Fix |
|---|---|---|
| F01 | blocker | Section retitled "No density-closure association is detected within a medium"; within-medium estimates now carry 95% bootstrap intervals (TV, film, stratified), and the text states that the intervals include strong negative associations and that absence would need a prespecified equivalence margin. Abstract and conclusion restated as non-detection. |
| F02 | major | Closure redefined on the set of locally opened questions in both numerator and denominator; undefined for an empty set, with such texts excluded; inherited questions excluded and counted separately; mapping to the coded setup rules stated. |
| F03 | major | Agreement reported by medium with bootstrap intervals and absolute discrepancies (film event-count ICC 0.21, mean difference 7.3 events); reliability claim restricted to television and prose; abstract and conclusion changed. |
| F04 | major | 77% described as a covariance allocation; regression R-squared 0.60 reported; shared runtime denominator noted; conclusion narrowed to sensitivity to length and source, with independent event inventories named as the requirement for separating causes. |
| F05 | major | Headline densest-episode comparison now uses the fixed 5-episode cohort (2 winners, by source not coder); availability-dependent winners (3) reported separately. |
| F06 | major | Spot-checker named as a separate session of claude-opus-5-5; figures labelled model-adjudicated agreement, not accuracy; figure panel (d) relabelled as model-model agreement. |
| F07 | major | The two counted setups are named (Neo's choice; Zion access codes, both paid off by the rescue); the love prophecy is stated as not coded as a setup. |
| F08 | major | Sims et al.'s event ratio (read in full, p. 3630) positioned as the direct predecessor; Toubia et al. demoted to a related pace measure; novelty located in source sensitivity, cross-medium corpus and joint setup-payoff coding. |
| F09 | major | Klauk, Köppe and Onea 2016 added (abstract depth) and engaged; kappa presented as an equal-weight setup-resolution proxy with its limitation; salience weighting named as needing independent judgments. |
| F10 | minor | Unit changed to events that resolve earlier questions. |
| F11 | minor | Moretti recorded as volume 2, issue 68. |
| F12 | minor | Roadmap paragraph replaced by the validity condition; thirty selected versus 29 coded works distinguished. |

Not done, by the owner's instruction to narrow instead of collecting new data: human or external-gold validation of event counts (for example LitBank), controlled summary budgets, salience-weighted closure, an equivalence test for the trade-off.

## Closure round 1 (Codex)

| Item | Fix |
|---|---|
| N02 (major) | Neo/Trinity: "8 of Trinity's 9 coded events also involve Neo", with the statement that shared agent tags do not establish two-body requirements and that each event's fate depends on the scene; the 0.86 is labelled bookkeeping on the unchanged coding, and no full rewrite was coded or measured. Abstract restated. |
| src-labatut | Passage narrowed to the survey's scope (character networks; non-character graphs excluded, preprint p. 5, read). |
| N01 (minor) | The 2016-text winner is attributed to the primary coder only. |
