# Brief

## Question

Can plot density, the number of story events per unit of story time or text, be measured as a property of a work from public plot summaries, and does it trade off against closure, the share of opened questions that a work answers?

## Claim

Represent a narrative as a sequence of events (the generators of a path category on story states) with dependency arcs and setups, where each setup opens a question that a functor to the order unraised < open < answered tracks. Plot density and closure are then well-defined counts. Measured on Wikipedia plot summaries of thirty works, coded by a pinned language model with a second model and a retest as reliability checks, event counts track summary length almost proportionally both across works and across different summaries of the same work. Density per minute of screen time is therefore dominated by how many words the summary spends per minute, and rankings of "the most plot-dense episode" change with the source. Closure is coded less reliably than event counts, and any density-closure association is to be reported as it comes out, including a null.

## Kind

Empirical measurement study with a formal definitional section (has_simulation: true). Data: frozen Wikipedia plot sections (English current and 2016 revisions, English episode tables, German articles), Wikidata runtimes, frozen model codings.

## Strongest serious alternative

Summaries compress works to a roughly fixed budget, so any summary-based count measures the summarizer, not the work. On this view the right instrument is the screenplay or the full text (Papalampidi et al. on screenplays; Sims et al. on literary text), and summary-based density is uninformative. The paper tests this directly through within-work variation in summary length, and accepts it where the data support it.

## Cornerstone literature

- Computational narrative: Reagan et al. 2016 (emotional arcs); Bamman, O'Connor and Smith 2013 (Wikipedia film summaries); Sims, Park and Bamman 2019 (literary event detection); Piper, So and Bamman 2021 (narrative theory for NLP); Chambers and Jurafsky 2008 (narrative event chains); Papalampidi, Keller and Lapata 2019 (turning points); Boyd, Blackburn and Pennebaker 2020 (narrative arc); Toubia, Berger and Eliashberg 2021 (speed and volume of stories); Wang et al. 2023 (pacing); Ahuja, Sclar and Tsvetkov 2025 (plot holes).
- Character networks: Moretti 2011; Labatut and Bost 2019.
- Causal and plot-unit models: Trabasso and van den Broek 1985; Lehnert 1981.
- Narratology of setups and payoffs: Barthes 1975 (nuclei and catalyses); Carroll 2007 (closure as answered questions); Genette 1980 (narrative speed).
- Measurement: Shrout and Fleiss 1979 (ICC); Hayes and Krippendorff 2007; Gilardi et al. 2023 (LLM annotation).
- Formal: Mac Lane (free category on a graph).
