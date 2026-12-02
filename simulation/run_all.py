"""Recorded analysis: reads the frozen corpus and frozen codings, writes output/results.json and figures.

No network access and no model calls happen here. Run through `papers run` (see README.md).
"""
from __future__ import annotations

import hashlib
import json
import platform
import sys
from pathlib import Path

import matplotlib

matplotlib.use("Agg")
import matplotlib.pyplot as plt  # noqa: E402
import numpy as np  # noqa: E402

from pdcore import narrative as nv  # noqa: E402
from pdcore import stats as st  # noqa: E402

HERE = Path(__file__).resolve().parent
DATA = HERE / "data"
OUT = HERE / "output"
SEED = 20261202
PRIMARY = "claude-opus-5-5__main"
SECOND = "claude-sonnet-5-5__main"
RETEST = "claude-opus-5-5__retest"
SOURCES = ("en_cur", "en_list", "en_old", "de_cur")
MEDIA = ("tv", "film", "prose")
COLORS = {"tv": "#257de0", "film": "#f47230", "prose": "#00b894"}
MARKERS = {"tv": "o", "film": "s", "prose": "^"}
NEO = ("neo", "thomas anderson", "anderson")
TRINITY = ("trinity",)


def r(x, d=4):
    return None if x is None or (isinstance(x, float) and not np.isfinite(x)) else round(float(x), d)


def load_corpus():
    corpus = {}
    for src in SOURCES:
        for f in sorted((DATA / "corpus" / src).glob("*.json")):
            corpus[(src, f.stem)] = json.loads(f.read_text())
    return corpus


def load_codings(corpus):
    codings, failures = {}, []
    root = DATA / "coding"
    for tagdir in sorted(p for p in root.iterdir() if p.is_dir()):
        for f in sorted(tagdir.rglob("*.json")):
            if f.name == "manifest.json":
                continue
            if ".invalid-" in f.name:
                failures.append({"coder": tagdir.name, "source": f.parent.name, "work": f.name.split(".")[0],
                                 "error": "unparseable response, recoded once"})
                continue
            raw = json.loads(f.read_text())
            src, wid = raw["source"], raw["work_id"]
            text = corpus[(src, wid)]["text"]
            if raw["text_sha256"] != hashlib.sha256(text.encode("utf-8")).hexdigest():
                raise SystemExit(f"summary hash mismatch for {tagdir.name}/{src}/{wid}")
            try:
                parsed = nv.parse_result(raw)
            except Exception as exc:  # noqa: BLE001
                failures.append({"coder": tagdir.name, "source": src, "work": wid, "error": str(exc)[:200]})
                continue
            codings[(tagdir.name, src, wid)] = nv.build(wid, src, tagdir.name, text, parsed)
    return codings, failures


def best_english(codings, coder, works):
    """Per work: the article plot section if it exists, otherwise the episode-table summary."""
    out = {}
    for w in works:
        for src in ("en_cur", "en_list"):
            if (coder, src, w["id"]) in codings:
                out[w["id"]] = codings[(coder, src, w["id"])]
                break
    return out


def corr_block(x, y, seed):
    x, y = np.asarray(x, float), np.asarray(y, float)
    rho = st.spearman(x, y)
    lo, hi = st.bootstrap_ci(st.spearman, x, y, seed=seed)
    p = st.permutation_p(st.spearman, x, y, seed=seed)
    return {"n": int(len(x)), "spearman": r(rho), "ci95": [r(lo), r(hi)], "perm_p": r(p)}


def verify_manifests():
    """Fail if any frozen corpus or coding file differs from its declared manifest hash."""
    checked = 0
    for root, name in ((DATA / "corpus", "manifest.json"), (DATA / "coding", "coding-manifest.json")):
        files = json.loads((root / name).read_text())["files"]
        for rel, digest in files.items():
            if hashlib.sha256((root / rel).read_bytes()).hexdigest() != digest:
                raise SystemExit(f"frozen file changed: {root / rel}")
            checked += 1
    return checked


def main():
    OUT.mkdir(exist_ok=True)
    n_verified = verify_manifests()
    works = json.loads((HERE / "works.json").read_text())
    wmap = {w["id"]: w for w in works}
    corpus = load_corpus()
    runtimes = json.loads((DATA / "corpus" / "runtimes.json").read_text())
    codings, failures = load_codings(corpus)
    res = {"meta": {"seed": SEED, "python": sys.version.split()[0], "numpy": np.__version__,
                    "matplotlib": matplotlib.__version__, "platform": platform.platform(),
                    "primary_coder": PRIMARY, "second_coder": SECOND, "retest_coder": RETEST,
                    "frozen_files_verified": n_verified},
           "parse_failures": failures}

    # ---- corpus description
    texts_by_source = {s: sorted(w for (src, w) in corpus if src == s and corpus[(src, w)]["text"]) for s in SOURCES}
    res["corpus"] = {
        "works": len(works),
        "texts_per_source": {s: len(v) for s, v in texts_by_source.items()},
        "texts_total": sum(len(v) for v in texts_by_source.values()),
        "words_per_source": {s: {"median": r(np.median([corpus[(s, w)]["words"] for w in v]), 1),
                                 "min": int(min(corpus[(s, w)]["words"] for w in v)),
                                 "max": int(max(corpus[(s, w)]["words"] for w in v))}
                             for s, v in texts_by_source.items() if v},
        "codings_per_coder": {c: sum(1 for k in codings if k[0] == c) for c in sorted({k[0] for k in codings})},
        "codings_total": len(codings),
        "missing_english": [w["id"] for w in works if ("en_cur", w["id"]) not in corpus and ("en_list", w["id"]) not in corpus],
    }
    film_words = [corpus[("en_cur", w["id"])]["words"] for w in works if w["medium"] == "film" and ("en_cur", w["id"]) in corpus]
    res["corpus"]["works_per_medium"] = {m: sum(1 for w in works if w["medium"] == m) for m in MEDIA}
    res["corpus"]["works_with_text"] = len({w for (_, w) in corpus if corpus[(_, w)]["text"]})
    res["corpus"]["tv_episode_table_only"] = sum(1 for w in works if w["medium"] == "tv" and ("en_list", w["id"]) in corpus
                                                 and ("en_cur", w["id"]) not in corpus)
    res["corpus"]["runtime_nominal_series"] = sum(1 for w in works if w["id"] in texts_by_source["en_list"] + texts_by_source["en_cur"]
                                                  and "series infobox" in str((runtimes.get(w["id"]) or {}).get("method", "")))
    res["corpus"]["parse_failures_recoded"] = sum(1 for f in failures if "recoded" in f["error"])
    res["corpus"]["film_en_cur_words"] = {"min": int(min(film_words)), "max": int(max(film_words)),
                                          "n_within_400_700": int(sum(400 <= x <= 700 for x in film_words)),
                                          "n": len(film_words)}

    # ---- per-coding measures table
    table = []
    for (coder, src, wid), c in sorted(codings.items()):
        m = nv.measures(c)
        rt = (runtimes.get(wid) or {}).get("minutes") if wmap[wid]["medium"] != "prose" else None
        m.update(coder=coder, source=src, work=wid, medium=wmap[wid]["medium"], runtime_min=rt,
                 events_per_10min=10 * m["events"] / rt if rt else None,
                 words_per_min=m["words"] / rt if rt else None)
        table.append(m)
    res["table"] = [{k: (r(v) if isinstance(v, float) else v) for k, v in row.items()} for row in table]
    T = {(row["coder"], row["source"], row["work"]): row for row in table}

    prim = best_english(codings, PRIMARY, works)
    pm = {w: nv.measures(c) for w, c in prim.items()}
    res["primary"] = {"n_works": len(pm),
                      "events_median": r(np.median([m["events"] for m in pm.values()]), 1),
                      "events_min": int(min(m["events"] for m in pm.values())),
                      "events_max": int(max(m["events"] for m in pm.values())),
                      "setups_total": int(sum(m["setups"] for m in pm.values())),
                      "payoffs_total": int(sum(m["payoffs"] for m in pm.values())),
                      "closure_pooled": r(sum(m["payoffs"] for m in pm.values()) / sum(m["setups"] for m in pm.values())),
                      "anchor_rate_pooled": r(np.mean([a is not None for c in prim.values() for a in c.anchors])),
                      "invalid_setups_total": int(sum(m["invalid_setups"] for m in pm.values()))}
    per_medium = {}
    for med in MEDIA:
        ws = [w for w in pm if wmap[w]["medium"] == med]
        cl = [pm[w]["closure"] for w in ws if pm[w]["closure"] is not None]
        per_medium[med] = {"n": len(ws), "closure_median": r(np.median(cl)),
                           "events_per_100_words_median": r(np.median([pm[w]["events_per_100_words"] for w in ws])),
                           "words_median": r(np.median([pm[w]["words"] for w in ws]), 1)}
    res["primary"]["per_medium"] = per_medium

    # ---- 1. reliability: second model and retest on identical texts
    def agreement(coder_b):
        keys = sorted(k[1:] for k in codings if k[0] == coder_b and (PRIMARY, *k[1:]) in codings)
        a = [nv.measures(codings[(PRIMARY, *k)]) for k in keys]
        b = [nv.measures(codings[(coder_b, *k)]) for k in keys]
        f1 = [nv.event_f1(codings[(PRIMARY, *k)], codings[(coder_b, *k)])["f1"] for k in keys]
        both = [(x["closure"], y["closure"]) for x, y in zip(a, b) if x["closure"] is not None and y["closure"] is not None]
        out = {"n_texts": len(keys),
               "events_icc": r(st.icc_2_1([x["events"] for x in a], [y["events"] for y in b])),
               "events_spearman": r(st.spearman([x["events"] for x in a], [y["events"] for y in b])),
               "events_ratio_median": r(np.median([y["events"] / x["events"] for x, y in zip(a, b)])),
               "event_f1_median": r(np.median(f1)),
               "density_icc": r(st.icc_2_1([x["events_per_100_words"] for x in a], [y["events_per_100_words"] for y in b])),
               "setups_icc": r(st.icc_2_1([x["setups"] for x in a], [y["setups"] for y in b])),
               "closure_icc": r(st.icc_2_1([p for p, _ in both], [q for _, q in both])),
               "closure_spearman": r(st.spearman([p for p, _ in both], [q for _, q in both])),
               "closure_mean_abs_diff": r(np.mean([abs(p - q) for p, q in both])),
               "closure_pooled_a": r(sum(x["payoffs"] for x in a) / sum(x["setups"] for x in a)),
               "closure_pooled_b": r(sum(y["payoffs"] for y in b) / sum(y["setups"] for y in b))}
        # by medium, with percentile bootstrap intervals over texts (seeded)
        rng = np.random.default_rng(SEED)
        def icc_ci(x, y, n_boot=2000):
            x, y = np.asarray(x, float), np.asarray(y, float)
            vals = []
            for _ in range(n_boot):
                i = rng.integers(0, len(x), len(x))
                if np.ptp(np.concatenate([x[i], y[i]])) == 0:
                    continue
                v = st.icc_2_1(x[i], y[i])
                if np.isfinite(v):
                    vals.append(v)
            lo, hi = np.quantile(vals, [0.025, 0.975])
            return [r(lo), r(hi)]
        out["events_icc_ci95"] = icc_ci([x["events"] for x in a], [y["events"] for y in b])
        out["density_icc_ci95"] = icc_ci([x["events_per_100_words"] for x in a], [y["events_per_100_words"] for y in b])
        out["closure_icc_ci95"] = icc_ci([p for p, _ in both], [q for _, q in both])
        by = {}
        for med in MEDIA:
            idx = [i for i, k in enumerate(keys) if wmap[k[1]]["medium"] == med]
            if len(idx) < 4:
                continue
            ea, eb = [a[i]["events"] for i in idx], [b[i]["events"] for i in idx]
            da, db = [a[i]["events_per_100_words"] for i in idx], [b[i]["events_per_100_words"] for i in idx]
            cb = [(a[i]["closure"], b[i]["closure"]) for i in idx if a[i]["closure"] is not None and b[i]["closure"] is not None]
            by[med] = {"n_texts": len(idx),
                       "events_icc": r(st.icc_2_1(ea, eb)), "events_icc_ci95": icc_ci(ea, eb),
                       "events_spearman": r(st.spearman(ea, eb)),
                       "events_mean_abs_diff": r(np.mean(np.abs(np.subtract(ea, eb))), 2),
                       "events_max_abs_diff": int(np.max(np.abs(np.subtract(ea, eb)))),
                       "events_median_rel_diff": r(np.median(np.abs(np.subtract(ea, eb)) / ((np.add(ea, eb)) / 2))),
                       "density_icc": r(st.icc_2_1(da, db)), "density_icc_ci95": icc_ci(da, db),
                       "closure_icc": r(st.icc_2_1(*zip(*cb))), "closure_icc_ci95": icc_ci(*zip(*cb)),
                       "closure_mean_abs_diff": r(np.mean([abs(p - q) for p, q in cb]))}
        out["by_medium"] = by
        return out, keys, a, b
    res["reliability"] = {}
    rel2, keys2, a2, b2 = agreement(SECOND)
    res["reliability"]["second_model"] = rel2
    if any(k[0] == RETEST for k in codings):
        res["reliability"]["retest"] = agreement(RETEST)[0]

    # ---- 2. length: do event counts track summary length across works and within works?
    xs = np.log([pm[w]["words"] for w in pm])
    ys = np.log([pm[w]["events"] for w in pm])
    res["length"] = {
        "between_works": {"n": len(pm), "elasticity": r(st.ols_slope(xs, ys)),
                          "elasticity_ci95": [r(v) for v in st.bootstrap_ci(st.ols_slope, xs, ys, seed=SEED)],
                          "spearman_events_words": r(st.spearman(xs, ys))}}
    g, lx, ly = [], [], []
    for (coder, src, wid), row in T.items():
        if coder == PRIMARY:
            g.append(wid); lx.append(np.log(row["words"])); ly.append(np.log(row["events"]))
    multi = {w for w in set(g) if g.count(w) >= 2}
    sel = [i for i, w in enumerate(g) if w in multi]
    gg, xx, yy = [g[i] for i in sel], [lx[i] for i in sel], [ly[i] for i in sel]
    res["length"]["within_works"] = {"n_works": len(multi), "n_texts": len(sel),
                                     "elasticity": r(st.within_slope(gg, xx, yy)),
                                     "elasticity_ci95": [r(v) for v in st.cluster_bootstrap_within(gg, xx, yy, seed=SEED)]}
    # English-only within-work elasticity (no language change)
    sel_en = [i for i, w in enumerate(g) if w in multi]
    en_rows = [(wid, np.log(row["words"]), np.log(row["events"])) for (coder, src, wid), row in T.items()
               if coder == PRIMARY and src in ("en_cur", "en_old", "en_list")]
    en_counts = {}
    for wid, _, _ in en_rows:
        en_counts[wid] = en_counts.get(wid, 0) + 1
    en_rows = [x for x in en_rows if en_counts[x[0]] >= 2]
    res["length"]["within_works_english"] = {
        "n_works": len({x[0] for x in en_rows}), "n_texts": len(en_rows),
        "elasticity": r(st.within_slope(*zip(*en_rows))),
        "elasticity_ci95": [r(v) for v in st.cluster_bootstrap_within(*zip(*en_rows), seed=SEED)]}
    del sel_en

    # ---- 3. density per unit of screen time and its decomposition
    screen = [w for w in pm if wmap[w]["medium"] != "prose" and (runtimes.get(w) or {}).get("minutes")]
    d = np.array([pm[w]["events"] / runtimes[w]["minutes"] for w in screen])
    wpm = np.array([pm[w]["words"] / runtimes[w]["minutes"] for w in screen])
    epw = np.array([pm[w]["events"] / pm[w]["words"] for w in screen])
    ld, lw, le = np.log(d), np.log(wpm), np.log(epw)
    share_words = float(np.cov(ld, lw)[0, 1] / np.var(ld, ddof=1))
    order = sorted(screen, key=lambda w: -pm[w]["events"] / runtimes[w]["minutes"])
    res["screen_density"] = {
        "n": len(screen), "runtime_missing": [w for w in pm if wmap[w]["medium"] != "prose" and w not in screen],
        "events_per_10min_median": r(10 * np.median(d), 2),
        "events_per_10min_min": r(10 * d.min(), 2), "events_per_10min_max": r(10 * d.max(), 2),
        "variance_share_words_per_minute": r(share_words), "variance_share_events_per_word": r(1 - share_words),
        "r_squared_log_density_on_log_words_per_min": r(st.pearson(ld, lw) ** 2),
        "spearman_density_words_per_min": r(st.spearman(d, wpm)),
        "spearman_density_inverse_runtime": r(st.spearman(d, [1 / runtimes[w]["minutes"] for w in screen])),
        "film_words_per_min_median": r(np.median([pm[w]["words"] / runtimes[w]["minutes"] for w in screen if wmap[w]["medium"] == "film"]), 2),
        "tv_words_per_min_median": r(np.median([pm[w]["words"] / runtimes[w]["minutes"] for w in screen if wmap[w]["medium"] == "tv"]), 2),
        "film_events_per_10min_median": r(10 * np.median([pm[w]["events"] / runtimes[w]["minutes"] for w in screen if wmap[w]["medium"] == "film"]), 2),
        "tv_events_per_10min_median": r(10 * np.median([pm[w]["events"] / runtimes[w]["minutes"] for w in screen if wmap[w]["medium"] == "tv"]), 2),
        "spearman_density_events_per_word": r(st.spearman(d, epw)),
        "ranking": [{"work": w, "events_per_10min": r(10 * pm[w]["events"] / runtimes[w]["minutes"], 2),
                     "words_per_min": r(pm[w]["words"] / runtimes[w]["minutes"], 2),
                     "runtime_min": runtimes[w]["minutes"], "source": prim[w].source} for w in order]}

    # ---- 4. stability of rankings across sources and coders
    def series(coder, src, key, ws):
        return [T[(coder, src, w)][key] for w in ws]
    stab = {}
    pairs = [("en_cur", "en_old"), ("en_cur", "de_cur"), ("en_cur", "en_list")]
    for s1, s2 in pairs:
        ws = sorted(w for w in wmap if (PRIMARY, s1, w) in T and (PRIMARY, s2, w) in T)
        if len(ws) < 4:
            continue
        ent = {"n": len(ws)}
        for key in ("events", "events_per_100_words", "closure", "words"):
            a = series(PRIMARY, s1, key, ws); b = series(PRIMARY, s2, key, ws)
            ok = [(x, y) for x, y in zip(a, b) if x is not None and y is not None]
            ent[key + "_spearman"] = r(st.spearman(*zip(*ok))) if len(ok) >= 4 else None
        ws_rt = [w for w in ws if (runtimes.get(w) or {}).get("minutes") and wmap[w]["medium"] != "prose"]
        if len(ws_rt) >= 4:
            a = [T[(PRIMARY, s1, w)]["events"] / runtimes[w]["minutes"] for w in ws_rt]
            b = [T[(PRIMARY, s2, w)]["events"] / runtimes[w]["minutes"] for w in ws_rt]
            ent["screen_n"] = len(ws_rt)
            ent["events_per_min_spearman"] = r(st.spearman(a, b))
            ent["top_work"] = [ws_rt[int(np.argmax(a))], ws_rt[int(np.argmax(b))]]
        ent["words_ratio_median"] = r(np.median([T[(PRIMARY, s2, w)]["words"] / T[(PRIMARY, s1, w)]["words"] for w in ws]))
        stab[f"{s1}_vs_{s2}"] = ent
    # TV: which episode is most plot-dense under each source and coder
    tv_top = {}
    for coder in (PRIMARY, SECOND, RETEST):
        for src in ("en_cur", "en_list", "en_old"):
            ws = [w for w in wmap if wmap[w]["medium"] == "tv" and (coder, src, w) in T and (runtimes.get(w) or {}).get("minutes")]
            if len(ws) >= 3:
                vals = {w: T[(coder, src, w)]["events"] / runtimes[w]["minutes"] for w in ws}
                tv_top[f"{coder}|{src}"] = {"n": len(ws), "top": max(vals, key=vals.get),
                                            "top_events_per_10min": r(10 * max(vals.values()), 2)}
    variant_sets = []
    for coder in (PRIMARY, SECOND, RETEST):
        for src in ("en_cur", "en_list", "en_old"):
            if f"{coder}|{src}" in tv_top:
                variant_sets.append((coder, src, {w for w in wmap if wmap[w]["medium"] == "tv" and (coder, src, w) in T}))
    common = sorted(set.intersection(*[v[2] for v in variant_sets]))
    common_top = {}
    for coder, src, _ in variant_sets:
        vals = {w: T[(coder, src, w)]["events"] / runtimes[w]["minutes"] for w in common}
        common_top[f"{coder}|{src}"] = {"top": max(vals, key=vals.get), "top_events_per_10min": r(10 * max(vals.values()), 2)}
    stab["tv_common_cohort"] = {"episodes": common, "n": len(common), "top_by_variant": common_top,
                                "distinct_winners": len({v["top"] for v in common_top.values()}),
                                "winners": sorted({v["top"] for v in common_top.values()})}
    stab["tv_most_dense_by_variant"] = tv_top
    stab["tv_distinct_winners"] = len({v["top"] for v in tv_top.values()})
    stab["tv_variants"] = len(tv_top)
    # ranks of each work across all primary-coder texts (events per 100 words)
    res["stability"] = stab

    # ---- 5. density versus closure
    ws = [w for w in pm if pm[w]["closure"] is not None]
    dens = [pm[w]["events_per_100_words"] for w in ws]
    clos = [pm[w]["closure"] for w in ws]
    tradeoff = {"primary_events_per_100_words": corr_block(dens, clos, SEED)}
    ws_s = [w for w in ws if w in screen]
    tradeoff["primary_events_per_min"] = corr_block([pm[w]["events"] / runtimes[w]["minutes"] for w in ws_s],
                                                    [pm[w]["closure"] for w in ws_s], SEED)
    sec = best_english(codings, SECOND, works)
    sm = {w: nv.measures(c) for w, c in sec.items()}
    ws2 = [w for w in sm if sm[w]["closure"] is not None]
    tradeoff["second_events_per_100_words"] = corr_block([sm[w]["events_per_100_words"] for w in ws2],
                                                         [sm[w]["closure"] for w in ws2], SEED)
    # pooled within-work: all primary codings, closure vs density, demeaned by work
    rows = [(row["work"], row["events_per_100_words"], row["closure"]) for row in table
            if row["coder"] == PRIMARY and row["closure"] is not None]
    tradeoff["all_primary_texts"] = corr_block([x[1] for x in rows], [x[2] for x in rows], SEED)
    for med in MEDIA:
        wm = [w for w in ws if wmap[w]["medium"] == med]
        tradeoff[f"primary_{med}"] = corr_block([pm[w]["events_per_100_words"] for w in wm], [pm[w]["closure"] for w in wm], SEED)
    for med in ("tv", "film"):
        wm = [w for w in ws_s if wmap[w]["medium"] == med]
        tradeoff[f"primary_events_per_min_{med}"] = corr_block([pm[w]["events"] / runtimes[w]["minutes"] for w in wm],
                                                               [pm[w]["closure"] for w in wm], SEED)
    # stratified test: n-weighted mean of within-medium Spearman, closure permuted within medium
    def strat_stat(wlist, dens_of, clos_of):
        tot, acc = 0, 0.0
        for med in MEDIA:
            wm = [w for w in wlist if wmap[w]["medium"] == med]
            if len(wm) >= 4:
                acc += len(wm) * st.spearman([dens_of(w) for w in wm], [clos_of(w) for w in wm])
                tot += len(wm)
        return acc / tot
    obs_s = strat_stat(ws, lambda w: pm[w]["events_per_100_words"], lambda w: pm[w]["closure"])
    rng_s = np.random.default_rng(SEED)
    cnt_s = 0
    for _ in range(5000):
        perm = {}
        for med in MEDIA:
            wm = [w for w in ws if wmap[w]["medium"] == med]
            shuffled = rng_s.permutation([pm[w]["closure"] for w in wm])
            perm.update(dict(zip(wm, shuffled)))
        if abs(strat_stat(ws, lambda w: pm[w]["events_per_100_words"], lambda w: perm[w])) >= abs(obs_s) - 1e-12:
            cnt_s += 1
    boot_s = []
    for _ in range(5000):
        pick = []
        for med in MEDIA:
            wm = [w for w in ws if wmap[w]["medium"] == med]
            pick += [wm[i] for i in rng_s.integers(0, len(wm), len(wm))]
        sub = {}
        vals_d, vals_c, meds = [], [], []
        v = 0.0
        tot = 0
        for med in MEDIA:
            wm = [w for w in pick if wmap[w]["medium"] == med]
            dd = [pm[w]["events_per_100_words"] for w in wm]
            cc = [pm[w]["closure"] for w in wm]
            if len(wm) >= 4 and np.ptp(dd) > 0 and np.ptp(cc) > 0:
                v += len(wm) * st.spearman(dd, cc)
                tot += len(wm)
        if tot:
            boot_s.append(v / tot)
    lo_s, hi_s = np.quantile(boot_s, [0.025, 0.975])
    tradeoff["stratified_events_per_100_words"] = {"n": len(ws), "weighted_within_medium_spearman": r(obs_s),
                                                   "ci95": [r(lo_s), r(hi_s)],
                                                   "perm_p": r((cnt_s + 1) / 5001)}
    res["tradeoff"] = tradeoff
    # closure by medium: films versus TV episodes (permutation test on the difference in means)
    tvc = np.array([pm[w]["closure"] for w in ws if wmap[w]["medium"] == "tv"])
    flc = np.array([pm[w]["closure"] for w in ws if wmap[w]["medium"] == "film"])
    prc = np.array([pm[w]["closure"] for w in ws if wmap[w]["medium"] == "prose"])
    rng = np.random.default_rng(SEED)
    pool = np.concatenate([tvc, flc]); obs = flc.mean() - tvc.mean(); cnt = 0
    for _ in range(10000):
        p = rng.permutation(pool)
        if abs(p[len(tvc):].mean() - p[:len(tvc)].mean()) >= abs(obs) - 1e-12:
            cnt += 1
    res["closure_by_medium"] = {"tv_mean": r(tvc.mean()), "film_mean": r(flc.mean()), "prose_mean": r(prc.mean()),
                                "film_minus_tv": r(obs), "perm_p": r((cnt + 1) / 10001),
                                "n_tv": len(tvc), "n_film": len(flc), "n_prose": len(prc),
                                "musil_closure": r(pm["musil"]["closure"]) if "musil" in pm else None,
                                "musil_rank_from_lowest": int(1 + sorted(ws, key=lambda w: pm[w]["closure"]).index("musil")) if "musil" in ws else None,
                                "resolves_prior_tv_mean": r(np.mean([pm[w]["resolves_prior"] for w in pm if wmap[w]["medium"] == "tv"]), 2),
                                "resolves_prior_film_mean": r(np.mean([pm[w]["resolves_prior"] for w in pm if wmap[w]["medium"] == "film"]), 2)}

    # ---- 6. The Matrix: what identifying Neo with Trinity does to the coded graph
    neo = {}
    for (coder, src, wid), c in sorted(codings.items()):
        if wid != "matrix":
            continue
        n = c.n_events
        both = [e for e in c.events if nv.has_agent(e, NEO) and nv.has_agent(e, TRINITY)]
        tri = [e for e in c.events if nv.has_agent(e, TRINITY)]
        neo_ev = [e for e in c.events if nv.has_agent(e, NEO)]
        idx = c.index()
        tri_ids = {e["id"] for e in tri}
        setups_tri = [s for s in c.setups if s["event"] in tri_ids or (s.get("payoff") in tri_ids)
                      or "trinity" in s.get("question", "").lower()]
        m = nv.measures(c)
        # rewrite: add one concealed-identity setup opened at the first Neo event, answered at the final event
        first_neo = min((idx[e["id"]] for e in neo_ev), default=0)
        new_span = (n - 1 - first_neo) / max(n - 1, 1)
        spans = [(idx[s["payoff"]] - idx[s["event"]]) / max(n - 1, 1) for s in c.setups if s.get("payoff")]
        neo[f"{coder}|{src}"] = {
            "events": n, "trinity_events": len(tri), "neo_events": len(neo_ev), "joint_events": len(both),
            "joint_share_of_trinity_events": r(len(both) / len(tri)) if tri else None,
            "setups": m["setups"], "setups_involving_trinity": len(setups_tri),
            "setups_involving_trinity_detail": [{"id": s_["id"], "question": s_.get("question"), "opened_at": s_["event"],
                                                 "payoff": s_.get("payoff"),
                                                 "trinity_at": ("opening " if s_["event"] in tri_ids else "")
                                                 + ("payoff" if s_.get("payoff") in tri_ids else "")} for s_ in setups_tri],
            "love_prophecy_coded_as_setup": any("love" in (s_.get("question") or "").lower() for s_ in c.setups),
            "closure": r(m["closure"]),
            "closure_after_adding_reveal": r((m["payoffs"] + 1) / (m["setups"] + 1)),
            "max_existing_span": r(max(spans)) if spans else None, "reveal_span": r(new_span),
            "joint_quotes": [e.get("quote") for e in both]}
    res["matrix_rewrite"] = neo
    mk = f"{PRIMARY}|en_cur"
    if mk in neo:
        res["matrix_rewrite_primary"] = {k: v for k, v in neo[mk].items() if k != "joint_quotes"}
    vals = [v["joint_share_of_trinity_events"] for v in neo.values() if v["joint_share_of_trinity_events"] is not None]
    res["matrix_rewrite_range"] = {"n_codings": len(neo), "joint_share_min": r(min(vals)), "joint_share_max": r(max(vals)),
                                   "joint_events_min": int(min(v["joint_events"] for v in neo.values())),
                                   "joint_events_max": int(max(v["joint_events"] for v in neo.values()))}

    # ---- 7. author spot-check of primary codings
    spot = json.loads((DATA / "spotcheck.json").read_text())
    sc = {"works": [], "events_checked": 0, "events_rejected": 0, "events_missed": 0,
          "setups_checked": 0, "setups_rejected": 0, "payoffs_disputed": 0, "setups_missed": 0}
    for item in spot["checks"]:
        c = codings[(PRIMARY, item["source"], item["work"])]
        sc["works"].append(item["work"])
        sc["events_checked"] += c.n_events
        sc["events_rejected"] += len(item["rejected_events"])
        sc["events_missed"] += len(item["missed_events"])
        sc["setups_checked"] += len(c.setups)
        sc["setups_rejected"] += len(item["rejected_setups"])
        sc["payoffs_disputed"] += len(item["disputed_payoffs"])
        sc["setups_missed"] += len(item["missed_setups"])
    sc["event_precision"] = r(1 - sc["events_rejected"] / sc["events_checked"])
    sc["event_recall"] = r((sc["events_checked"] - sc["events_rejected"]) /
                           (sc["events_checked"] - sc["events_rejected"] + sc["events_missed"]))
    sc["setup_precision"] = r(1 - sc["setups_rejected"] / sc["setups_checked"])
    sc["n_works"] = len(sc["works"])
    res["spotcheck"] = sc

    figures(res, pm, T, runtimes, wmap, screen, codings)
    (OUT / "results.json").write_text(json.dumps(res, indent=1, ensure_ascii=False))
    (OUT / "execution.json").write_text(json.dumps({"status": "completed", "steps": ["analysis", "figures"],
                                                    "meta": res["meta"]}, indent=1))
    print(json.dumps({k: res[k] for k in ("primary", "reliability", "length", "tradeoff", "closure_by_medium")}, indent=1))


def figures(res, pm, T, runtimes, wmap, screen, codings):
    plt.rcParams.update({"font.size": 13, "axes.titlesize": 14, "axes.labelsize": 13, "legend.fontsize": 12,
                         "xtick.labelsize": 12, "ytick.labelsize": 12, "font.family": "DejaVu Sans"})
    fig, axes = plt.subplots(2, 2, figsize=(12, 10))
    # (a) events against words, all primary texts, lines joining texts of the same work
    ax = axes[0, 0]
    byw = {}
    for (coder, src, wid), row in T.items():
        if coder == PRIMARY:
            byw.setdefault(wid, []).append((row["words"], row["events"]))
    for wid, pts in byw.items():
        pts.sort()
        med = wmap[wid]["medium"]
        if len(pts) > 1:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], color=COLORS[med], lw=1, alpha=0.6)
        ax.scatter([p[0] for p in pts], [p[1] for p in pts], color=COLORS[med], marker=MARKERS[med], s=36,
                   edgecolor="white", linewidth=0.6, zorder=3)
    for med in MEDIA:
        ax.scatter([], [], color=COLORS[med], marker=MARKERS[med], s=36, label={"tv": "TV episode", "film": "film", "prose": "prose"}[med])
    xx = np.array([40, 8000])
    ax.plot(xx, xx * np.median([v["events"] / v["words"] for v in pm.values()]), color="#777777", ls="--", lw=1,
            label="constant events per word")
    ax.set_xscale("log"); ax.set_yscale("log")
    ax.set_xlabel("summary length (words)"); ax.set_ylabel("coded events")
    ax.set_title("(a) Coded events against summary length", loc="left")
    ax.legend(frameon=False, loc="upper left")
    # (b) screen density against summary words per minute
    ax = axes[0, 1]
    for w in screen:
        med = wmap[w]["medium"]
        x = pm[w]["words"] / runtimes[w]["minutes"]; y = 10 * pm[w]["events"] / runtimes[w]["minutes"]
        ax.scatter(x, y, color=COLORS[med], marker=MARKERS[med], s=48, edgecolor="white", linewidth=0.6, zorder=3)
    top = res["screen_density"]["ranking"][:3]
    for t in top:
        w = t["work"]
        ax.annotate(wmap[w]["label"].split(":")[-1].strip(), (t["words_per_min"], t["events_per_10min"]),
                    textcoords="offset points", xytext=(6, -4), fontsize=11, color="#333333")
    ax.set_xlabel("summary words per minute of runtime"); ax.set_ylabel("events per 10 minutes")
    ax.set_title("(b) Events per minute against words per minute", loc="left")
    # (c) density against closure
    ax = axes[1, 0]
    for w, m in pm.items():
        if m["closure"] is None:
            continue
        med = wmap[w]["medium"]
        ax.scatter(m["events_per_100_words"], m["closure"], color=COLORS[med], marker=MARKERS[med], s=48,
                   edgecolor="white", linewidth=0.6, zorder=3)
    ax.set_xlabel("events per 100 summary words"); ax.set_ylabel("closure (paid-off share of setups)")
    rho = res["tradeoff"]["primary_events_per_100_words"]
    ax.set_title(f"(c) Closure against density (Spearman {rho['spearman']:.2f})", loc="left")
    ax.set_ylim(-0.05, 1.05)
    # (d) coder agreement on event counts
    ax = axes[1, 1]
    for (coder, src, wid), row in T.items():
        if coder != "claude-sonnet-5-5__main" or (PRIMARY, src, wid) not in T:
            continue
        med = wmap[wid]["medium"]
        ax.scatter(T[(PRIMARY, src, wid)]["events"], row["events"], color=COLORS[med], marker=MARKERS[med], s=48,
                   edgecolor="white", linewidth=0.6, zorder=3)
    lim = max(max(r_["events"] for r_ in T.values()), 10) * 1.1
    ax.plot([0, lim], [0, lim], color="#777777", ls="--", lw=1)
    ax.set_xlim(0, lim); ax.set_ylim(0, lim)
    ax.set_xlabel("events, first coder"); ax.set_ylabel("events, second model")
    icc = res["reliability"]["second_model"]["events_icc"]
    ax.set_title(f"(d) Model-model agreement, events (ICC {icc:.2f})", loc="left")
    for a in axes.flat:
        a.spines[["top", "right"]].set_visible(False)
        a.grid(True, color="#e6e6e6", lw=0.6)
        a.set_axisbelow(True)
    fig.tight_layout()
    fig.savefig(OUT / "fig_density.png", dpi=200)
    plt.close(fig)


if __name__ == "__main__":
    main()
