# Sources

Identity of every reference was checked on 2 December 2026 against Crossref (DOI records), DataCite (arXiv DOI), the ACL Anthology (BibTeX records for entries without DOIs), OpenLibrary (Genette) and the MediaWiki API (Wikipedia guidelines). Abstracts were read through OpenAlex or Semantic Scholar where available. No full text of a journal article was read. All source claims in claims.yaml stay `verified: false` for the independent reviewer.

## Bibliography

- Ahuja, K., Sclar, M., Tsvetkov, Y. (2025). Finding flawed fictions. arXiv 2504.11900. DataCite identity; abstract read. Supports: plot-hole detection as the closest benchmark; distinguishes inconsistency from unanswered questions.
- Bamman, D., O'Connor, B., Smith, N. A. (2013). Learning latent personas of film characters. ACL 2013, 352-361. ACL Anthology identity only. Cited for its use of Wikipedia plot summaries as a corpus, which is the paper's well-known content; abstract not retrieved, so the claim stays out of claims.yaml.
- Barthes, R. (1975). An introduction to the structural analysis of narrative. New Literary History 6(2). Crossref identity only (Crossref lists the translator Lionel Duisit as second author; the CSL entry lists him as translator). Cited for cardinal functions and catalyses, well-known content; not in claims.yaml.
- Boyd, R. L., Blackburn, K. G., Pennebaker, J. W. (2020). The narrative arc. Science Advances 6(32), eaba2196. Crossref identity; abstract read.
- Carroll, N. (2007). Narrative closure. Philosophical Studies 135(1), 1-15. Crossref identity only; abstract not retrievable. Cited for the erotetic account of closure, its well-known content; not in claims.yaml.
- Chambers, N., Jurafsky, D. (2008). Unsupervised learning of narrative event chains. ACL-08: HLT, 789-797. ACL Anthology identity only.
- Gilardi, F., Alizadeh, M., Kubli, M. (2023). ChatGPT outperforms crowd workers for text-annotation tasks. PNAS 120(30). Crossref identity; abstract read.
- Genette, G. (1980). Narrative discourse: An essay in method. Cornell University Press, trans. J. E. Lewin. OpenLibrary identity (ISBN 9780801410994; OpenLibrary lists first publication 1979). Cited for the distinction between story time and the duration of the telling; not inspected.
- Labatut, V., Bost, X. (2019). Extraction and analysis of fictional character networks. ACM Computing Surveys 52(5). Crossref identity (issued 2019, issue dated 2020); abstract read.
- Lehnert, W. G. (1981). Plot units and narrative summarization. Cognitive Science 5(4), 293-331. Crossref identity only.
- Mac Lane, S. (1978). Categories for the working mathematician. Springer, GTM 5. Crossref identity for DOI 10.1007/978-1-4757-4721-8 (issued 1978 in the record). Cited for the free category on a graph, a standard construction; no page locator given.
- Moretti, F. (2011). Network theory, plot analysis. New Left Review 68, 80-102. Crossref identity (DOI 10.64590/vko); text not read.
- Papalampidi, P., Keller, F., Lapata, M. (2019). Movie plot analysis via turning point identification. EMNLP-IJCNLP 2019, 1707-1717. Crossref identity; abstract read.
- Piper, A., So, R. J., Bamman, D. (2021). Narrative theory for computational narrative understanding. EMNLP 2021, 298-311. Crossref identity only.
- Reagan, A. J., et al. (2016). The emotional arcs of stories are dominated by six basic shapes. EPJ Data Science 5, 31. Crossref identity; abstract read.
- Shrout, P. E., Fleiss, J. L. (1979). Intraclass correlations. Psychological Bulletin 86(2), 420-428. Crossref identity. Used for the ICC(2,1) formula implemented in simulation/pdcore/stats.py and unit-tested.
- Sims, M., Park, J. H., Bamman, D. (2019). Literary event detection. ACL 2019, 3623-3634. Crossref identity; abstract read (F1 73.9).
- Toubia, O., Berger, J., Eliashberg, J. (2021). How quantifying the shape of stories predicts their success. PNAS 118(26). Crossref identity; abstract read. The terms speed, volume and circuitousness are the paper's; the abstract describes measures of the semantic path.
- Wang, Y., Yang, K., Liu, X., Klein, D. (2023). Improving pacing in long-form story planning. Findings of EMNLP 2023, 10788-10845. Crossref identity; abstract read.
- Wikipedia contributors. Wikipedia:Manual of Style/Film, revision 1387086544, section Plot. Read in full through the MediaWiki API.
- Wikipedia contributors. Wikipedia:Manual of Style/Television, revision 1386000484, section Plot section length. Read in full through the MediaWiki API.

## Data sources

- Wikipedia plot sections (English and German), CC BY-SA 4.0; page titles, revision IDs and timestamps per text in simulation/data/corpus/. German plot sections sometimes include non-plot subsections; headings matching a fixed list of non-plot terms were dropped at extraction, and the remainder was coded as fetched.
- Wikidata durations (CC0) and Wikipedia infobox runtime fields; the method for each runtime is recorded in simulation/data/corpus/runtimes.json.

## Gaps

- The seed report's work list was used; its interpretations were not.
- No source in claims.yaml was read beyond its abstract except the two Wikipedia guideline sections.
