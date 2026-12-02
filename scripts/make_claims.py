"""Generate claims.yaml for plot-density from sentence anchors; checks values locally before writing."""
import json
import re
import sys
from decimal import Decimal, ROUND_HALF_UP
from pathlib import Path

import yaml

REPO = Path(sys.argv[1]) if len(sys.argv) > 1 else Path(__file__).resolve().parents[1]
md = (REPO / "paper" / "PAPER.md").read_text()
body = " ".join(md.split())
res = json.loads((REPO / "simulation" / "output" / "results.json").read_text())
FILE = "simulation/output/results.json"


def sentence(start):
    """Full sentence beginning with `start` (sentence ends at '. ' or end of paragraph; 'Mr. ' protected)."""
    i = body.find(start)
    assert i >= 0, start
    prot = body.replace("Mr. ", "Mr# ")
    j = i + len(start)
    m = re.search(r"[.!?;](?= [A-Z\"$*(@#!]|$)", prot[j:])
    end = j + m.end() if m else len(body)
    # stop at a paragraph-level heading marker if any
    return body[i:end]


def span(start, end):
    i = body.find(start)
    assert i >= 0, start
    j = body.find(end, i)
    assert j >= 0, end
    return body[i:j + len(end)]


def get(ptr):
    v = res
    for k in ptr.strip("/").split("/"):
        v = v[int(k)] if isinstance(v, list) else v[k]
    return v


def row(coder, src, work):
    for i, r in enumerate(res["table"]):
        if r["coder"] == coder and r["source"] == src and r["work"] == work:
            return i
    raise KeyError((coder, src, work))


def rank_index(work):
    return next(i for i, r in enumerate(res["screen_density"]["ranking"]) if r["work"] == work)


claims = []
NUM = re.compile(r"(?<![\w.+−-])[+−-]?(?:\d+(?:\.\d+)?)(?:\\?%)?(?!\w|\.\d)")


def comp(cid, start, reported, ptr, units, conditions, decimals=None, scale=None):
    passage = sentence(start)
    val = Decimal(str(get(ptr))) * Decimal(str(scale or 1))
    rep = Decimal(reported.replace("%", ""))
    if decimals is not None:
        assert val.quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP) == rep, (cid, val, rep)
    else:
        assert val == rep, (cid, val, rep)
    toks = [t.strip("$") for t in NUM.findall(passage)]
    assert reported in toks, (cid, reported, passage)
    ev = {"file": FILE, "run_id": "analysis", "pointer": ptr, "reported": reported}
    if scale is not None:
        ev["scale"] = scale
    if decimals is not None:
        ev["decimals"] = decimals
    ev["units"] = units
    ev["conditions"] = conditions
    claims.append({"id": cid, "kind": "computation", "passage": passage, "evidence": ev})


def text(cid, kind, passage, rationale):
    assert " ".join(passage.split()) in body, cid
    claims.append({"id": cid, "kind": kind, "passage": passage, "rationale": rationale})


def source(cid, passage, citation, locator, depth, note, quote=None):
    assert passage in body, cid
    ev = {"citation_id": citation, "locator": locator, "depth": depth, "verified": False, "verification_note": note}
    if quote:
        ev["quote"] = quote
    claims.append({"id": cid, "kind": "source", "passage": passage, "evidence": ev})


PRIM = "primary coder claude-opus-5-5, best English text per work (article plot section, else episode table)"
O, S = "claude-opus-5-5__main", "claude-sonnet-5-5__main"

# ---------------- abstract
comp("abs-texts", "We froze 77 Wikipedia", "77", "/corpus/texts_total", "texts", "frozen corpus, all four sources")
comp("abs-works", "We froze 77 Wikipedia", "29", "/corpus/works_with_text", "works", "works with at least one fetched plot text")
for rep, ptr in [("0.86", "/reliability/second_model/events_icc"), ("0.21", "/reliability/second_model/by_medium/film/events_icc"),
                 ("0.69", "/reliability/second_model/closure_icc")]:
    comp(f"abs-rel-{ptr.split('/')[-2]}-{ptr.split('/')[-1]}", "Event counts agreed between models overall", rep, ptr, "ICC(2,1)",
         "same texts, primary versus second model", decimals=2)
comp("abs-elasticity", "Event counts grew with summary length", "0.54", "/length/within_works_english/elasticity",
     "log-log slope", "within-work, English texts, primary coder", decimals=2)
comp("abs-variance", "For screen works, a covariance allocation", "77%", "/screen_density/variance_share_words_per_minute",
     "percent of variance", "19 screen works, primary coder", decimals=0, scale=100)
comp("abs-cohort", "For screen works, a covariance allocation", "5", "/stability/tv_common_cohort/n", "episodes", "episodes with texts in every coder-by-English-source combination")
comp("abs-strat", "No within-medium association between density", "0.00", "/tradeoff/stratified_events_per_100_words/weighted_within_medium_spearman",
     "Spearman rho", PRIM, decimals=2)
comp("abs-strat-lo", "No within-medium association between density", "-0.40", "/tradeoff/stratified_events_per_100_words/ci95/0", "Spearman rho", "stratified bootstrap, 5000 resamples", decimals=2)
comp("abs-strat-hi", "No within-medium association between density", "0.41", "/tradeoff/stratified_events_per_100_words/ci95/1", "Spearman rho", "stratified bootstrap, 5000 resamples", decimals=2)
comp("abs-joint", "Identifying Neo with Trinity", "8", "/matrix_rewrite_primary/joint_events", "events", "The Matrix, current English section, primary coder")
comp("abs-trinity", "Identifying Neo with Trinity", "9", "/matrix_rewrite_primary/trinity_events", "events", "The Matrix, current English section, primary coder")
text("abs-interp", "interpretation", "Summary-based density is sensitive to summary length and source; separating editorial compression from differences between works needs independent event inventories.",
     "Summarizes the length, runtime and source results; the remedy is a methodological requirement, not a tested result.")
text("abs-def", "definition", sentence("A narrative is a sequence of events generating a path category"), "Compressed statement of the definitions section.")
text("abs-neo-question", "interpretation", sentence("Identifying Neo with Trinity"), "The one added question is the concealed identity; see the rewrite section.")

# ---------------- opening example
bb = lambda src: row(O, src, "bb-s5e14")
comp("bb-words-cur", "The English Wikipedia article on the Breaking Bad", "394", f"/table/{bb('en_cur')}/words", "words", "current revision plot section")
comp("bb-words-old", "In December 2016 the same section", "820", f"/table/{bb('en_old')}/words", "words", "revision current on 1 December 2016")
comp("bb-words-list", "In December 2016 the same section", "208", f"/table/{bb('en_list')}/words", "words", "episode table in the season article")
comp("bb-events-cur", "Coded by one procedure", "31", f"/table/{bb('en_cur')}/events", "events", "primary coder, current section")
comp("bb-events-old", "Coded by one procedure", "35", f"/table/{bb('en_old')}/events", "events", "primary coder, 2016 section")
comp("bb-events-list", "Coded by one procedure", "19", f"/table/{bb('en_list')}/events", "events", "primary coder, episode table")
text("design-overview", "interpretation", span("A count of events measures a work only if", "leave more setups unresolved."),
     "States the validity condition the paper tests.")

# ---------------- definitions
text("def-events", "definition", span("A summary narrates events", "are not events."), "Defines states, events and the path category; standard free-category construction (Mac Lane).")
text("def-deps", "definition", span("A dependency arc", "what a summary states."), "Defines dependency arcs as in causal-network models of narrative.")
text("def-questions", "definition", span("Let $Q$ be the three-element order", "as in a serial episode."), "Defines question status as a functor to a three-element order; monotone maps between orders are functors.")
text("def-measures", "definition", span("Plot density per unit of text is", "called an unfixed morphism."), "Defines density per text and per runtime and closure.")
text("def-commute", "interpretation", span("Every directed graph generates a free category", "summary narrates them."), "States the limits of the categorical vocabulary for linear sequences.")
text("def-identity", "assumption", span("The identity $n/T", "mainly by their brevity."), "The decomposition is an algebraic identity; the brevity consequence assumes fixed summary budgets.")
source("src-wpfilm", sentence("Wikipedia's guidelines ask for film plot summaries"), "wpfilm2026", "section Plot (revision 1387086544)", "fulltext",
       "Read the Plot section of the guideline through the MediaWiki API on 2 December 2026.",
       "Plot summaries for feature films should be between 400 and 700 words.")
source("src-wptv", sentence("Wikipedia's guidelines ask for film plot summaries"), "wptv2026", "section Plot section length (revision 1386000484)", "fulltext",
       "Read the Plot section length section through the MediaWiki API on 2 December 2026.",
       "Episode articles should have a prose plot summary of no more than 400 words.")

# ---------------- prior work
source("src-reagan", sentence("@reagan2016 classified"), "reagan2016", "abstract", "abstract", "Abstract read via OpenAlex: six core emotional arcs from 1,327 Gutenberg stories.")
source("src-boyd", sentence("@boyd2020 measured staging"), "boyd2020", "abstract", "abstract", "Abstract read via OpenAlex: staging, plot progression and cognitive tension across about 40,000 traditional narratives.")
source("src-toubia", sentence("@toubia2021 represented texts"), "toubia2021", "abstract", "abstract", "Abstract read via OpenAlex: texts as paths in a semantic space; measures of the path; movies, TV shows and papers. The names speed, volume and circuitousness are from the paper's framing; the abstract describes features of the semantic path.")
source("src-wang", sentence("@wang2023 treated pacing"), "wang2023", "abstract", "abstract", "Abstract read via OpenAlex: a concreteness evaluator controls pacing in outline generation.")
source("src-labatut", sentence("Character networks, in which vertices are characters"), "labatut2019", "author preprint arXiv:1907.02704v1, introduction, p. 5; abstract", "fulltext", "Abstract read via OpenAlex; introduction of the author preprint read (p. 5), which excludes non-character graphs such as scene transition and narrative structure graphs from the review. The journal version was not compared page by page; the quote omits two bracketed reference numbers. Moretti 2011 identity only.", "Note that certain authors extract other types of graphs (non-character-based) from works of fiction, such as scene transition graphs, or narrative structure graphs, but we do not include them in this review.")
source("src-sims", sentence("@sims2019 annotated realis events in novels"), "sims2019", "section 4.1, p. 3627; abstract", "fulltext",
       "Full ACL PDF read (aclanthology.org/P19-1353): agreement on a five-text double annotation in section 4.1; best detector F1 73.9 in the abstract.",
       "We find the agreement rate to be high (82.1 F-score for event identification and a chance-corrected Cohen's kappa of 0.813).")
source("src-sims-ratio", sentence("They also computed the direct predecessor"), "sims2019", "section 6, p. 3630", "fulltext",
       "Full ACL PDF read: section 6 defines the event ratio and event distance; Table 4 reports them by prestige and popularity.",
       "we simply calculate the average event ratio in each novel (the number of realis events normalized by the number of tokens)")
source("src-klauk", sentence("@klauk2016 reconstructed that account"), "klauk2016", "abstract", "abstract",
       "Crossref identity checked; abstract read via OpenAlex and Semantic Scholar (presiding macro questions; closure of narratives or plots; whether closure comes in grades). The full text was not retrievable from this session.")
text("sims-unit", "interpretation", sentence("Their unit is an event-trigger token"), "Contrasts Sims et al.'s token-level trigger count with this paper's occurrence count in summaries.")
text("closure-proxy", "interpretation", span("The fraction $\\kappa$ is a setup-resolution proxy", "which this study does not have."), "Equal weighting is a stated limitation; a salience test would need independent judgments.")
source("src-papalampidi", sentence("@papalampidi2019 annotated turning points"), "papalampidi2019", "abstract", "abstract", "Abstract read via OpenAlex for the turning-point part. The Bamman et al. clause rests on the ACL Anthology record (identity) and is not verified here.")
source("src-ahuja", sentence("A related computational task is plot-hole detection"), "ahuja2025", "abstract", "abstract", "Abstract read via Semantic Scholar: plot holes as inconsistencies in a story's internal logic; FlawedFictions benchmark.")
text("novelty", "interpretation", span("Relative to the event ratio of @sims2019", "in categorical form."), "Novelty located against Sims et al.'s event ratio, read in full.")
source("src-gilardi", sentence("Language-model annotation has outperformed"), "gilardi2023", "abstract", "abstract", "Abstract read via OpenAlex: zero-shot ChatGPT exceeded crowd workers on relevance, stance, topic and frame tasks.")

# ---------------- data
text("design-works", "definition", span("The thirty selected works are those discussed", "results describe these works."), "Sample definition; the list is in simulation/works.json.")
text("design-texts", "definition", span("A separate script fetched the plot sections", "the German article's plot section."), "Data provenance as implemented in fetch_corpus.py and recorded in data/corpus/manifest.json.")
comp("texts-total", "The dataset holds 77 texts", "77", "/corpus/texts_total", "texts", "all sources")
for rep, k in [("26", "en_cur"), ("9", "en_list"), ("24", "en_old"), ("18", "de_cur")]:
    comp(f"texts-{k}", "The dataset holds 77 texts", rep, f"/corpus/texts_per_source/{k}", "texts", f"source {k}")
comp("english-works", "The Dark episode", "29", "/primary/n_works", "works", PRIM)
comp("table-only", "A further 3 episodes", "3", "/corpus/tv_episode_table_only", "episodes", "television works with an episode-table summary but no own article")
comp("film-min", "The current English film summaries", "540", "/corpus/film_en_cur_words/min", "words", "current English film plot sections")
comp("film-max", "The current English film summaries", "806", "/corpus/film_en_cur_words/max", "words", "current English film plot sections")
comp("film-within", "The current English film summaries", "7", "/corpus/film_en_cur_words/n_within_400_700", "films", "within 400 to 700 words")
comp("film-n", "The current English film summaries", "10", "/corpus/film_en_cur_words/n", "films", "films with a current English section")
comp("runtime-nominal", "Runtimes come from Wikidata", "4", "/corpus/runtime_nominal_series", "episodes", "episodes with English text whose runtime is the series nominal length")
text("design-coders", "definition", span("The primary coder was", "drawn with a fixed seed."), "Coder identities and passes as run by code_events.py; the retest sample uses random.Random(20261202).")
comp("parse-fail", "Of the primary responses, 2 were", "2", "/corpus/parse_failures_recoded", "responses", "primary coder, unparseable JSON recoded once")
comp("codings", "The analysis uses 122 codings", "122", "/corpus/codings_total", "codings", "all coders and passes")
comp("spot-works", "The author, a separate session of", "2", "/spotcheck/n_works", "works", "author spot-check")
for rep, k, dec in [("65", "events_checked", None), ("1", "events_rejected", None), ("4", "events_missed", None),
                    ("0.98", "event_precision", 2), ("0.94", "event_recall", 2)]:
    comp(f"spot-{k}", "Of 65 coded events", rep, f"/spotcheck/{k}", "events or share", "author spot-check of two primary codings", decimals=dec)
comp("spot-setups", "Of 10 setups none", "10", "/spotcheck/setups_checked", "setups", "author spot-check")
comp("spot-setups-missed", "Of 10 setups none", "1", "/spotcheck/setups_missed", "setups", "author spot-check")

# ---------------- reliability
R2, RT = "/reliability/second_model", "/reliability/retest"
comp("rel-n", "On the 35 texts coded by both models", "35", f"{R2}/n_texts", "texts", "texts coded by both models")
comp("rel-icc", "On the 35 texts coded by both models", "0.86", f"{R2}/events_icc", "ICC(2,1)", "event counts, primary vs second model", decimals=2)
comp("rel-rho", "On the 35 texts coded by both models", "0.94", f"{R2}/events_spearman", "Spearman rho", "event counts, primary vs second model", decimals=2)
comp("rel-ratio", "The second model found more events", "1.12", f"{R2}/events_ratio_median", "ratio", "second/primary event counts", decimals=2)
comp("rel-f1", "The second model found more events", "0.83", f"{R2}/event_f1_median", "F1", "quote-token Jaccard matching at 0.5", decimals=2)
comp("rel-dens", "Events per 100 words agreed", "0.93", f"{R2}/density_icc", "ICC(2,1)", "events per 100 words", decimals=2)
comp("rel-setups", "Setup counts agreed at", "0.79", f"{R2}/setups_icc", "ICC(2,1)", "setup counts", decimals=2)
comp("rel-closure", "Setup counts agreed at", "0.69", f"{R2}/closure_icc", "ICC(2,1)", "closure", decimals=2)
comp("rel-closure-mad", "Setup counts agreed at", "0.14", f"{R2}/closure_mean_abs_diff", "closure share", "mean absolute difference per text", decimals=2)
B = f"{R2}/by_medium"
for rep_, ptr, dec in [("0.93", f"{B}/tv/events_icc", 2), ("0.84", f"{B}/tv/events_icc_ci95/0", 2), ("0.98", f"{B}/tv/events_icc_ci95/1", 2),
                       ("15", f"{B}/tv/n_texts", None), ("0.86", f"{B}/prose/events_icc", 2), ("0.72", f"{B}/prose/events_icc_ci95/0", 2),
                       ("0.93", f"{B}/prose/events_icc_ci95/1", 2), ("10", f"{B}/prose/n_texts", None), ("0.21", f"{B}/film/events_icc", 2),
                       ("-0.06", f"{B}/film/events_icc_ci95/0", 2), ("0.50", f"{B}/film/events_icc_ci95/1", 2), ("10", f"{B}/film/n_texts", None),
                       ("7.3", f"{B}/film/events_mean_abs_diff", 1), ("16", f"{B}/film/events_max_abs_diff", None)]:
    comp("rel-med-" + ptr.replace(B + "/", "").replace("/", "-"), "The intraclass correlation for event counts was 0.93", rep_, ptr,
         "ICC(2,1), texts or events", "second model versus primary, by medium; percentile bootstrap over texts", decimals=dec)
for rep_, ptr in [("0.54", f"{B}/film/density_icc"), ("0.15", f"{B}/film/density_icc_ci95/0"), ("0.78", f"{B}/film/density_icc_ci95/1")]:
    comp("rel-film-dens-" + ptr.split("/")[-1], "For films, events per 100 words agreed", rep_, ptr, "ICC(2,1)", "films, events per 100 words", decimals=2)
for rep_, ptr in [("0.35", f"{R2}/closure_icc_ci95/0"), ("0.87", f"{R2}/closure_icc_ci95/1")]:
    comp("rel-closure-ci-" + ptr.split("/")[-1], "Closure agreement had a pooled interval", rep_, ptr, "ICC(2,1)", "pooled closure, bootstrap", decimals=2)
text("rel-interp", "interpretation", span("Film summaries have similar lengths", "film rankings by event count are not."), "Restricts the reliability claim to media where agreement is high.")
comp("rel-retest-ev", "The retest of the primary model", "0.87", f"{RT}/events_icc", "ICC(2,1)", "ten-work retest, event counts", decimals=2)
comp("rel-retest-cl", "The retest of the primary model", "0.82", f"{RT}/closure_icc", "ICC(2,1)", "ten-work retest, closure", decimals=2)

# ---------------- length
L = "/length"
comp("len-n", "Across the 29 works with English text, the elasticity", "29", f"{L}/between_works/n", "works", PRIM)
comp("len-el", "Across the 29 works with English text, the elasticity", "0.53", f"{L}/between_works/elasticity", "log-log slope", PRIM, decimals=2)
comp("len-lo", "Across the 29 works with English text, the elasticity", "0.35", f"{L}/between_works/elasticity_ci95/0", "log-log slope", "percentile bootstrap, 5000 resamples", decimals=2)
comp("len-hi", "Across the 29 works with English text, the elasticity", "0.68", f"{L}/between_works/elasticity_ci95/1", "log-log slope", "percentile bootstrap, 5000 resamples", decimals=2)
comp("len-rho", "Across the 29 works with English text, the elasticity", "0.59", f"{L}/between_works/spearman_events_words", "Spearman rho", PRIM, decimals=2)
W = f"{L}/within_works_english"
comp("len-w-texts", "Across 55 English texts", "55", f"{W}/n_texts", "texts", "English texts of works with at least two")
comp("len-w-works", "Across 55 English texts", "25", f"{W}/n_works", "works", "works with at least two English texts")
comp("len-w-el", "Across 55 English texts", "0.54", f"{W}/elasticity", "log-log slope", "within-work, demeaned by work", decimals=2)
comp("len-w-lo", "Across 55 English texts", "0.43", f"{W}/elasticity_ci95/0", "log-log slope", "cluster bootstrap by work", decimals=2)
comp("len-w-hi", "Across 55 English texts", "0.77", f"{W}/elasticity_ci95/1", "log-log slope", "cluster bootstrap by work", decimals=2)
A = f"{L}/within_works"
comp("len-a-el", "Adding the German texts gave", "0.67", f"{A}/elasticity", "log-log slope", "within-work, all sources", decimals=2)
comp("len-a-lo", "Adding the German texts gave", "0.45", f"{A}/elasticity_ci95/0", "log-log slope", "cluster bootstrap by work", decimals=2)
comp("len-a-hi", "Adding the German texts gave", "1.04", f"{A}/elasticity_ci95/1", "log-log slope", "cluster bootstrap by work", decimals=2)
comp("len-a-texts", "Adding the German texts gave", "74", f"{A}/n_texts", "texts", "all sources")
comp("len-a-works", "Adding the German texts gave", "26", f"{A}/n_works", "works", "all sources")
text("len-interp", "interpretation", span("If summary-based density were a property of the work", "in relative terms."), "Reads the elasticity against its two limiting cases, zero and one.")

# ---------------- screen density
D = "/screen_density"
comp("sd-n", "For the 19 screen works", "19", f"{D}/n", "works", "screen works with English text and runtime")
comp("sd-med", "For the 19 screen works", "3.77", f"{D}/events_per_10min_median", "events per 10 minutes", PRIM, decimals=2)
comp("sd-min", "For the 19 screen works", "2.00", f"{D}/events_per_10min_min", "events per 10 minutes", PRIM, decimals=2)
comp("sd-max", "For the 19 screen works", "7.83", f"{D}/events_per_10min_max", "events per 10 minutes", PRIM, decimals=2)
comp("sd-tv", "Television episodes had a median of", "5.45", f"{D}/tv_events_per_10min_median", "events per 10 minutes", "television episodes", decimals=2)
comp("sd-film", "Television episodes had a median of", "2.66", f"{D}/film_events_per_10min_median", "events per 10 minutes", "films", decimals=2)
comp("sd-tv-w", "The summaries gave television a median", "9.36", f"{D}/tv_words_per_min_median", "words per minute", "television episodes", decimals=2)
comp("sd-film-w", "The summaries gave television a median", "5.80", f"{D}/film_words_per_min_median", "words per minute", "films", decimals=2)
comp("sd-share", "Using the identity", "77%", f"{D}/variance_share_words_per_minute", "percent of variance", "covariance decomposition of log density", decimals=0, scale=100)
comp("sd-share2", "Using the identity", "23%", f"{D}/variance_share_events_per_word", "percent of variance", "covariance decomposition of log density", decimals=0, scale=100)
comp("sd-r2", "The allocation is algebraic", "0.60", f"{D}/r_squared_log_density_on_log_words_per_min", "R-squared", "OLS of log density on log words per minute", decimals=2)
comp("sd-rho-w", "The rank correlation of density with words per minute", "0.80", f"{D}/spearman_density_words_per_min", "Spearman rho", "screen works", decimals=2)
comp("sd-rho-t", "The rank correlation of density with words per minute", "0.84", f"{D}/spearman_density_inverse_runtime", "Spearman rho", "screen works", decimals=2)
comp("sd-aot-rt", "Short episodes rank as dense in part", "23", f"{D}/ranking/{rank_index('aot-s4e20')}/runtime_min", "minutes", "Attack on Titan episode, nominal season-4 length")
comp("sd-inc-rt", "Short episodes rank as dense in part", "148", f"{D}/ranking/{rank_index('inception')}/runtime_min", "minutes", "Inception, Wikidata duration")

# ---------------- stability
ST = "/stability"
comp("st-old-n", "Between the current English sections and their 2016", "24", f"{ST}/en_cur_vs_en_old/n", "works", "works with both texts")
comp("st-old-d", "Between the current English sections and their 2016", "0.71", f"{ST}/en_cur_vs_en_old/events_per_100_words_spearman", "Spearman rho", "events per 100 words", decimals=2)
comp("st-old-e", "Between the current English sections and their 2016", "0.53", f"{ST}/en_cur_vs_en_old/events_spearman", "Spearman rho", "event counts", decimals=2)
comp("st-de-n", "Between English and German sections", "18", f"{ST}/en_cur_vs_de_cur/n", "works", "works with both texts")
comp("st-de-d", "Between English and German sections", "0.32", f"{ST}/en_cur_vs_de_cur/events_per_100_words_spearman", "Spearman rho", "events per 100 words", decimals=2)
comp("st-de-e", "Between English and German sections", "0.29", f"{ST}/en_cur_vs_de_cur/events_spearman", "Spearman rho", "event counts", decimals=2)
comp("st-de-c", "Between English and German sections", "0.12", f"{ST}/en_cur_vs_de_cur/closure_spearman", "Spearman rho", "closure", decimals=2)
comp("st-old-pm", "Rank correlations of events per minute", "0.97", f"{ST}/en_cur_vs_en_old/events_per_min_spearman", "Spearman rho", "screen works", decimals=2)
comp("st-old-pm-n", "Rank correlations of events per minute", "15", f"{ST}/en_cur_vs_en_old/screen_n", "works", "screen works with both texts")
comp("st-de-pm", "Rank correlations of events per minute", "0.71", f"{ST}/en_cur_vs_de_cur/events_per_min_spearman", "Spearman rho", "films", decimals=2)
comp("st-de-pm-n", "Rank correlations of events per minute", "10", f"{ST}/en_cur_vs_de_cur/screen_n", "films", "films with both texts")
text("st-top-film", "interpretation", sentence("The film ranked densest per minute was"), "Read from /stability/en_cur_vs_de_cur/top_work in the recorded results.")
comp("st-cohort", "On the 5 episodes with texts in all", "5", f"{ST}/tv_common_cohort/n", "episodes", "fixed common cohort")
comp("st-variants", "On the 5 episodes with texts in all", "5", f"{ST}/tv_variants", "variants", "coder by English source")
comp("st-common-winners", "On the 5 episodes with texts in all", "2", f"{ST}/tv_common_cohort/distinct_winners", "episodes", "distinct densest episodes on the common cohort")
comp("st-winners", "When each combination uses every episode", "3", f"{ST}/tv_distinct_winners", "episodes", "distinct densest episodes, availability-dependent")
comp("st-aot-rt", "\"Memories of the Future\" appears only", "23", f"{D}/ranking/{rank_index('aot-s4e20')}/runtime_min", "minutes", "nominal season-4 episode length")
comp("st-aot-wpm", "\"Memories of the Future\" appears only", "13.7", f"{D}/ranking/{rank_index('aot-s4e20')}/words_per_min", "words per minute", "episode-table summary", decimals=1)

# ---------------- trade-off
T = "/tradeoff"
comp("to-n", "Across the 29 works, the rank correlation", "29", f"{T}/primary_events_per_100_words/n", "works", PRIM)
comp("to-rho", "Across the 29 works, the rank correlation", "-0.24", f"{T}/primary_events_per_100_words/spearman", "Spearman rho", PRIM, decimals=2)
comp("to-lo", "Across the 29 works, the rank correlation", "-0.60", f"{T}/primary_events_per_100_words/ci95/0", "Spearman rho", "percentile bootstrap", decimals=2)
comp("to-hi", "Across the 29 works, the rank correlation", "0.16", f"{T}/primary_events_per_100_words/ci95/1", "Spearman rho", "percentile bootstrap", decimals=2)
comp("to-p", "Across the 29 works, the rank correlation", "0.20", f"{T}/primary_events_per_100_words/perm_p", "p", "two-sided permutation, 10000 draws", decimals=2)
comp("to-rho2", "Across the 29 works, the rank correlation", "-0.17", f"{T}/second_events_per_100_words/spearman", "Spearman rho", "second model codings", decimals=2)
comp("to-p2", "Across the 29 works, the rank correlation", "0.37", f"{T}/second_events_per_100_words/perm_p", "p", "two-sided permutation", decimals=2)
comp("to-pm-n", "Using events per minute on the 19", "19", f"{T}/primary_events_per_min/n", "works", "screen works")
comp("to-pm", "Using events per minute on the 19", "-0.50", f"{T}/primary_events_per_min/spearman", "Spearman rho", "screen works", decimals=2)
comp("to-pm-lo", "Using events per minute on the 19", "-0.83", f"{T}/primary_events_per_min/ci95/0", "Spearman rho", "percentile bootstrap", decimals=2)
comp("to-pm-hi", "Using events per minute on the 19", "-0.06", f"{T}/primary_events_per_min/ci95/1", "Spearman rho", "percentile bootstrap", decimals=2)
comp("to-pm-p", "Using events per minute on the 19", "0.03", f"{T}/primary_events_per_min/perm_p", "p", "two-sided permutation", decimals=2)
comp("to-tv", "No association was detected within media", "0.09", f"{T}/primary_events_per_min_tv/spearman", "Spearman rho", "television episodes, events per minute", decimals=2)
comp("to-film", "No association was detected within media", "-0.21", f"{T}/primary_events_per_min_film/spearman", "Spearman rho", "films, events per minute", decimals=2)
comp("to-strat", "No association was detected within media", "0.00", f"{T}/stratified_events_per_100_words/weighted_within_medium_spearman", "Spearman rho", "n-weighted within-medium", decimals=2)
for rep_, ptr in [("-0.78", f"{T}/primary_events_per_min_tv/ci95/0"), ("0.73", f"{T}/primary_events_per_min_tv/ci95/1"),
                  ("-0.73", f"{T}/primary_events_per_min_film/ci95/0"), ("0.75", f"{T}/primary_events_per_min_film/ci95/1"),
                  ("-0.40", f"{T}/stratified_events_per_100_words/ci95/0"), ("0.41", f"{T}/stratified_events_per_100_words/ci95/1")]:
    comp("to-ci-" + ptr.replace(T + "/", "").replace("/", "-"), "No association was detected within media", rep_, ptr, "Spearman rho", "percentile bootstrap", decimals=2)
text("to-interp", "interpretation", sentence("These intervals include strong negative associations"), "Non-detection is not equivalence; no equivalence margin was prespecified.")
comp("to-strat-p", "No association was detected within media", "0.99", f"{T}/stratified_events_per_100_words/perm_p", "p", "stratified permutation, 5000 draws", decimals=2)
C = "/closure_by_medium"
comp("cl-tv", "Mean closure was 0.55", "0.55", f"{C}/tv_mean", "closure share", "television episodes", decimals=2)
comp("cl-film", "Mean closure was 0.55", "0.87", f"{C}/film_mean", "closure share", "films", decimals=2)
comp("cl-prose", "Mean closure was 0.55", "0.80", f"{C}/prose_mean", "closure share", "prose", decimals=2)
comp("cl-diff", "Mean closure was 0.55", "0.32", f"{C}/film_minus_tv", "closure share", "films minus episodes", decimals=2)
comp("cl-p", "Mean closure was 0.55", "0.003", f"{C}/perm_p", "p", "two-sided permutation, 10000 draws", decimals=3)
comp("cl-prior", "Episodes also contained events that resolve", "2.44", f"{C}/resolves_prior_tv_mean", "resolution events per episode", "events coded as resolving questions opened before the text", decimals=2)
comp("cl-musil", "Musil's unfinished novel", "0.50", f"{C}/musil_closure", "closure share", "The Man Without Qualities, current English section", decimals=2)
comp("cl-musil-rank", "Musil's unfinished novel", "6", f"{C}/musil_rank_from_lowest", "rank", "from lowest closure")
comp("cl-musil-n", "Musil's unfinished novel", "29", "/primary/n_works", "works", PRIM)
text("cl-interp", "interpretation", sentence("Serial episodes open questions for later episodes"), "Explains the medium difference by unit boundaries; supported by the resolves-prior counts.")

# ---------------- Neo/Trinity
M = "/matrix_rewrite_primary"
text("neo-proposal", "interpretation", "In the terms above the proposal does two things.", "Structural reading of the proposal.")
text("neo-question", "interpretation", sentence("It adds one question, who Neo is"), "The added question is defined by the rewrite, not measured.")
text("fig-caption", "definition", sentence("(a) Coded events against summary length for every primary coding"), "Figure caption describing panel (a).")
comp("neo-events", "The current English summary codes", "34", f"{M}/events", "events", "The Matrix, primary coder")
comp("neo-setups", "The current English summary codes", "6", f"{M}/setups", "setups", "The Matrix, primary coder")
comp("neo-closure", "The current English summary codes", "0.83", f"{M}/closure", "closure share", "The Matrix, primary coder", decimals=2)
comp("neo-closure2", "Adding one paid-off identity question", "0.86", f"{M}/closure_after_adding_reveal", "closure share", "one added setup paid off", decimals=2)
comp("neo-span", "Adding one paid-off identity question", "1.00", f"{M}/reveal_span", "share of event sequence", "first Neo event to last event", decimals=2)
comp("neo-maxspan", "Adding one paid-off identity question", "0.52", f"{M}/max_existing_span", "share of event sequence", "longest coded setup-payoff pair", decimals=2)
text("neo-quotient", "interpretation", span("It also identifies two vertices", "two separate bodies."), "The merge is a quotient of the character set; consistency requires no event needing two bodies.")
comp("neo-tri", "In the primary coding, 8 of Trinity's 9 coded events", "9", f"{M}/trinity_events", "events", "The Matrix, primary coder")
comp("neo-joint", "In the primary coding, 8 of Trinity's 9 coded events", "8", f"{M}/joint_events", "events", "events with both Neo and Trinity as agents")
R = "/matrix_rewrite_range"
comp("neo-n", "Across the 4 codings of The Matrix", "4", f"{R}/n_codings", "codings", "all codings of The Matrix")
comp("neo-min", "Across the 4 codings of The Matrix", "0.58", f"{R}/joint_share_min", "share", "joint share of Trinity events", decimals=2)
comp("neo-max", "Across the 4 codings of The Matrix", "1.00", f"{R}/joint_share_max", "share", "joint share of Trinity events", decimals=2)
comp("neo-set-tri", "Of the 6 coded setups", "2", f"{M}/setups_involving_trinity", "setups", "setups with Trinity at either end or in the question")
comp("neo-set-all", "Of the 6 coded setups", "6", f"{M}/setups", "setups", "The Matrix, primary coder")
text("neo-bookkeeping", "interpretation", sentence("This is bookkeeping on the existing coding"), "The 0.86 is (payoffs + 1)/(setups + 1) on the unchanged coding; no rewritten narrative was coded.")
text("neo-tags", "interpretation", span("A shared agent tag does not show", "which the coding does not record."), "Joint agent tags do not establish two-body requirements; scene-level judgment is needed.")
text("neo-prophecy", "interpretation", sentence("The prophecy that Trinity would fall in love with the One"), "Checked against the frozen primary coding: no setup question mentions love (matrix_rewrite_primary/love_prophecy_coded_as_setup is false).")
text("concl", "interpretation", span("Closure, as a setup-resolution proxy", "leave room for one."), "Summarizes the trade-off result without claiming absence.")
text("neo-cost", "interpretation", span("As proposed, the rewrite removes a second agent", "was not measured."), "States the structural change of the proposal; its density effect was not measured.")

# ---------------- conclusion
text("limits", "interpretation", span("Three limits matter.", "against human annotation."), "States the sample, coder-family and spot-check limits.")
text("availability", "definition", span("The plot texts are excerpts", "`simulation/data/coding/`."), "Licences, tool versions and dates of data collection.")
text("date", "definition", 'date: "December 2026"', "Publication month in the front matter.")

ledger = {"schema": 1, "coverage": "pending", "reviewed_manuscript_sha256": None, "claims": claims,
          "runs": [{"id": "analysis", "required": True, "record": "verification/analysis.json"}]}
(REPO / "claims.yaml").write_text(yaml.safe_dump(ledger, sort_keys=False, allow_unicode=True, width=10000))
print(len(claims), "claims;", sum(c["kind"] == "computation" for c in claims), "computation;", sum(c["kind"] == "source" for c in claims), "source")
