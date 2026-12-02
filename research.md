# Research

Findings, tiered by source proximity. T1 primary, T2 authoritative secondary, T3 reference, T4 general web (leads only).

## Findings

- [T1] Wikipedia's film guideline asks for plot summaries "between 400 and 700 words", longer only for unconventional or complicated plots. Wikipedia:Manual of Style/Film, revision 1387086544, section Plot (read via the MediaWiki API, 2 December 2026). Supports: summary length is set by editorial policy, not by the film.
- [T1] Wikipedia's television guideline caps episode-table summaries at 200 words and episode-article plot sections at 400 words. Wikipedia:Manual of Style/Television, revision 1386000484, section Plot section length. Supports: the same budget logic for television, with two tiers.
- [T1] Bamman, O'Connor and Smith 2013 built their film-persona model on Wikipedia plot summaries (ACL Anthology P13-1035; identity checked). Supports: Wikipedia summaries are an established computational corpus. Abstract not retrieved.
- [T1] Papalampidi, Keller and Lapata 2019 annotate turning points in plot synopses and project them onto screenplay scenes (abstract read via OpenAlex). Supports: synopses are used as a compressed view of screenplays; closest prior instrument for plot structure from synopses.
- [T1] Sims, Park and Bamman 2019 define literary events as events depicted as taking place in the novel's imagined world; their best detector reaches an F1 of 73.9 (abstract read). Supports: event identification is itself an annotation problem with modest ceilings.
- [T1] Toubia, Berger and Eliashberg 2021 measure speed, volume and circuitousness of texts as paths in a semantic embedding space, across movies, TV shows and papers (abstract read). Supports: closest prior quantitative notion of narrative pace; it is embedding-based, not event-based.
- [T1] Boyd, Blackburn and Pennebaker 2020 find staging, plot progression and cognitive tension across about 40,000 narratives with word-category measures (abstract read). Supports: a lexical "plot progression" index exists; it is not a count of events or setups.
- [T1] Wang, Yang, Liu and Klein 2023 treat pacing as the concreteness level of outline events and train an evaluator to control it (abstract read). Supports: pacing in generation research is granularity, which is the same confound a summary's budget introduces.
- [T1] Reagan et al. 2016 cluster emotional arcs of 1,327 Gutenberg stories into six shapes (abstract read). Supports: computational plot work often measures sentiment trajectories, not events.
- [T1] Labatut and Bost 2019 survey character networks extracted from fiction (abstract read); Moretti 2011 uses character networks for plot analysis (identity only). Supports: graph methods in the field are mostly character-interaction graphs.
- [T1] Ahuja, Sclar and Tsvetkov 2025 synthesize plot holes in stories and find language models struggle to detect them, with performance degrading as stories lengthen (abstract read). Supports: closest prior work on continuity, which is distinct from closure of setups.
- [T1] Gilardi, Alizadeh and Kubli 2023 report that a language model outperformed crowd workers on several annotation tasks (abstract read). Supports: model coding is an established instrument, with reliability that has to be measured per task.
- [T2] Trabasso and van den Broek 1985 represent narratives as causal networks of events (identity only). Lehnert 1981 represents plots as graphs of affect-state units for summarization (identity only). Barthes 1975 separates cardinal functions (nuclei) from catalyses (identity only). Carroll 2007 treats closure as the answering of the questions a narrative raises (identity only). Genette 1980 defines narrative speed as the relation between story duration and text length (identity only).
- [T2] Mac Lane: every directed graph generates a free category whose arrows are paths (identity only; standard construction).
- [T4] The seed report (gitignored) analysed thirty works qualitatively and declined to compute density scores without annotation. Used only for the work list.
