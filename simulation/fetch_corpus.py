"""Fetch and freeze the plot-summary corpus (run separately, never by run_all.py).

Sources, all through the MediaWiki API (text licensed CC BY-SA 4.0):
  en_cur  plot section of the work's own English Wikipedia article, current revision
  en_old  the same section in the revision current on OLD_DATE (if the section existed then)
  en_list the short episode summary in the English season or episode-list article (television only)
  de_cur  plot section ("Handlung", "Inhalt", ...) of the German Wikipedia article (films and prose)
Runtimes come from Wikidata property P2047 (duration).

Every record stores the page title, revision ID, revision timestamp, fetch time and extracted text.
Output: data/corpus/<source>/<work_id>.json, data/corpus/runtimes.json, data/corpus/manifest.json.

Usage: uv run python fetch_corpus.py
"""
from __future__ import annotations

import datetime as dt
import hashlib
import html
import json
import re
import time
import urllib.parse
import urllib.request
from html.parser import HTMLParser
from pathlib import Path

HERE = Path(__file__).resolve().parent
OUT = HERE / "data" / "corpus"
UA = {"User-Agent": "PlotDensityCorpus/0.1 (+https://github.com/piatra-institute/papers-plot-density)"}
OLD_DATE = "2016-12-01T00:00:00Z"
EN_SECTIONS = ("plot", "plot summary", "synopsis", "summary", "plot synopsis", "story")
DE_SECTIONS = ("handlung", "inhalt", "inhaltsangabe", "handlung des films", "handlung und aufbau", "zusammenfassung")


def api(host: str, **params):
    time.sleep(0.6)
    params.update(format="json", formatversion="2")
    url = f"https://{host}/w/api.php?" + urllib.parse.urlencode(params)
    for attempt in range(4):
        try:
            with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as r:
                return json.load(r)
        except Exception:  # noqa: BLE001 - retry transient HTTP errors
            time.sleep(10 * (attempt + 1))
    raise RuntimeError(f"failed: {url}")


class TextExtractor(HTMLParser):
    """Collects paragraph and list-item text; skips references, tables, hatnotes and edit links."""

    SKIP_CLASSES = ("reference", "mw-editsection", "hatnote", "navbox", "thumb", "infobox", "noprint",
                    "mw-empty-elt", "metadata", "ambox", "reflist", "mw-references-wrap", "references",
                    "error", "mw-ext-cite-error", "notelist", "refbegin", "reference-text", "Vorlage_Literatur")

    NON_PLOT = re.compile(r"anspielung|hintergrund|interpretation|analys|thema|themen|motiv|rezeption|production|"
                          r"cast|trivia|unterschied|deutung|stil|struktur|sprache|entstehung|figuren|personen|"
                          r"character|theme|style|reception|adaptation|verfilmung|kritik", re.I)

    def __init__(self):
        super().__init__(convert_charrefs=True)
        self.heading: list[str] | None = None
        self.excluded = False
        self.excluded_headings: list[str] = []
        self.depth_skip = 0
        self.stack: list[tuple[str, bool]] = []
        self.blocks: list[str] = []
        self.cur: list[str] | None = None

    def handle_starttag(self, tag, attrs):
        a = dict(attrs)
        cls = a.get("class") or ""
        skip = tag in ("style", "script", "table", "sup", "figure") or any(c in cls.split() for c in self.SKIP_CLASSES)
        if tag in ("br", "img", "hr", "meta", "link", "wbr"):
            return
        self.stack.append((tag, skip))
        if skip:
            self.depth_skip += 1
        if tag in ("h2", "h3", "h4", "h5") and self.depth_skip == 0:
            self.heading = []
        if tag in ("p", "li", "dd") and self.depth_skip == 0 and self.cur is None and not self.excluded:
            self.cur = []
            self.cur_tag = tag

    def handle_endtag(self, tag):
        if tag in ("h2", "h3", "h4", "h5") and self.heading is not None:
            title = "".join(self.heading).strip()
            self.excluded = bool(self.NON_PLOT.search(title))
            if self.excluded:
                self.excluded_headings.append(title)
            self.heading = None
        while self.stack:
            t, skip = self.stack.pop()
            if skip:
                self.depth_skip -= 1
            if t == tag:
                break
        if self.cur is not None and tag == getattr(self, "cur_tag", None):
            text = re.sub(r"\s+", " ", "".join(self.cur)).strip()
            if text:
                self.blocks.append(text)
            self.cur = None

    def handle_data(self, data):
        if self.heading is not None and self.depth_skip == 0:
            self.heading.append(data)
        if self.cur is not None and self.depth_skip == 0:
            self.cur.append(data)


def html_to_text(fragment: str) -> str:
    p = TextExtractor()
    p.feed(fragment)
    text = "\n\n".join(p.blocks)
    text = re.sub(r"\[\d+\]|\[[a-z]\]|\[citation needed\]|\[note \d+\]", "", text)
    return text.strip()


def strip_tags(s: str) -> str:
    return html.unescape(re.sub(r"<[^>]+>", "", s)).strip()


def find_section(sections, names):
    for s in sections:
        if str(s.get("level")) == "2" and strip_tags(s["line"]).lower() in names:
            return s["index"]
    return None


def plot_section(host: str, names, page: str | None = None, oldid: int | None = None):
    ref = {"oldid": oldid} if oldid else {"page": page, "redirects": 1}
    s = api(host, action="parse", prop="sections|revid", **ref)
    if "error" in s:
        return None
    idx = find_section(s["parse"]["sections"], names)
    if idx is None:
        return {"title": s["parse"]["title"], "revid": s["parse"].get("revid"), "section": None, "text": ""}
    p = api(host, action="parse", prop="text|revid", section=idx, disabletoc=1, **ref)
    line = next(strip_tags(x["line"]) for x in s["parse"]["sections"] if x["index"] == idx)
    return {"title": p["parse"]["title"], "revid": p["parse"].get("revid"), "section": line,
            "text": html_to_text(p["parse"]["text"]), "html": p["parse"]["text"]}


def rev_meta(host: str, revid: int):
    r = api(host, action="query", prop="revisions", revids=revid, rvprop="ids|timestamp|size")
    rev = r["query"]["pages"][0]["revisions"][0]
    return {"revid": rev["revid"], "timestamp": rev["timestamp"]}


def old_revid(host: str, title: str, when: str):
    r = api(host, action="query", prop="revisions", titles=title, rvlimit=1, rvstart=when, rvdir="older",
            rvprop="ids|timestamp", redirects=1)
    pg = r["query"]["pages"][0]
    revs = pg.get("revisions") or []
    return revs[0]["revid"] if revs else None


def norm_title(s: str) -> str:
    return re.sub(r"[^a-z0-9]", "", s.lower())


def episode_summary(host: str, list_page: str, episode: str):
    """Return the ShortSummary text of `episode` from an episode-table article, or None."""
    p = api(host, action="parse", page=list_page, prop="text|revid", redirects=1)
    if "error" in p:
        return None
    doc = p["parse"]["text"]
    rows = re.split(r"(?=<tr)", doc)
    target = norm_title(episode)
    for i, row in enumerate(rows):
        if "vevent" not in row:
            continue
        cells = re.findall(r'<td class="summary"[^>]*>(.*?)</td>', row, flags=re.S)
        if not cells:
            continue
        title = strip_tags(cells[0])
        first = re.findall(r'"([^"]+)"', title.replace("“", '"').replace("”", '"'))
        name = first[0] if first else title
        if norm_title(name) == target:
            m = None
            for nxt in rows[i + 1:i + 4]:  # two-part episodes put a second numbered row before the summary
                m = re.search(r'<td class="description"[^>]*>(.*)', nxt, flags=re.S)
                if m:
                    break
            if not m:
                return None
            body = m.group(1).split("</td>")[0]
            text = html_to_text(body if "<p" in body else f"<p>{body}</p>")
            return {"title": p["parse"]["title"], "revid": p["parse"].get("revid"), "section": f"episode table: {episode}",
                    "text": text, "html": body}
    return None


def wikidata_runtime(host: str, title: str):
    r = api(host, action="query", prop="pageprops", titles=title, redirects=1)
    qid = r["query"]["pages"][0].get("pageprops", {}).get("wikibase_item")
    if not qid:
        return None
    time.sleep(1.2)
    url = f"https://www.wikidata.org/wiki/Special:EntityData/{qid}.json"
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as resp:
        ent = json.load(resp)["entities"][qid]
    claims = ent.get("claims", {}).get("P2047", [])
    vals = []
    for c in claims:
        dv = c["mainsnak"].get("datavalue", {}).get("value", {})
        unit = dv.get("unit", "")
        if unit.endswith("/Q7727"):
            vals.append(float(dv["amount"]))
        elif unit.endswith("/Q11574"):
            vals.append(float(dv["amount"]) / 60)
        elif unit.endswith("/Q25235"):
            vals.append(float(dv["amount"]) * 60)
    return {"qid": qid, "lastrevid": ent.get("lastrevid"), "minutes_all": vals,
            "minutes": max(vals) if vals else None}


def wikidata_episode_runtime(label: str, series_hint: str):
    """Find a television-episode item by its label and series name in the description; return its P2047."""
    time.sleep(1.2)
    url = ("https://www.wikidata.org/w/api.php?" + urllib.parse.urlencode(
        {"action": "wbsearchentities", "search": label, "language": "en", "limit": 20, "format": "json"}))
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=60) as resp:
        hits = json.load(resp).get("search", [])
    for h in hits:
        if series_hint.lower() in (h.get("description") or "").lower():
            time.sleep(1.2)
            u = f"https://www.wikidata.org/wiki/Special:EntityData/{h['id']}.json"
            with urllib.request.urlopen(urllib.request.Request(u, headers=UA), timeout=60) as resp:
                ent = json.load(resp)["entities"][h["id"]]
            vals = []
            for c in ent.get("claims", {}).get("P2047", []):
                dv = c["mainsnak"].get("datavalue", {}).get("value", {})
                if dv.get("unit", "").endswith("/Q7727"):
                    vals.append(float(dv["amount"]))
            return {"qid": h["id"], "lastrevid": ent.get("lastrevid"), "description": h.get("description"),
                    "minutes_all": vals, "minutes": max(vals) if vals else None}
    return None


def infobox_runtime(host: str, page: str):
    """Runtime in minutes from the `length`/`runtime` field of an article's infobox (mean of a range)."""
    r = api(host, action="parse", page=page, prop="wikitext|revid", section=0, redirects=1)
    if "error" in r:
        return None
    wt = r["parse"]["wikitext"]
    m = re.search(r"\|\s*(?:length|runtime|running_time)\s*=\s*([^\n]+)", wt)
    if not m:
        return None
    field = re.sub(r"<!--.*?-->|<ref.*?(?:/>|</ref>)", "", m.group(1))
    # numbers directly followed by "minutes" (a range such as 41-49 minutes contributes both ends)
    nums = []
    for a, b in re.findall(r"(\d+(?:\.\d+)?)(?:\s*[\u2013-]\s*(\d+(?:\.\d+)?))?\s*min", field):
        nums += [float(a)] + ([float(b)] if b else [])
    if not nums:
        return None
    return {"page": r["parse"]["title"], "revid": r["parse"].get("revid"), "field": field.strip()[:120],
            "minutes": sum(nums) / len(nums)}


def have(source: str, wid: str) -> bool:
    return (OUT / source / f"{wid}.json").exists()


def save(source: str, wid: str, rec: dict):
    d = OUT / source
    d.mkdir(parents=True, exist_ok=True)
    rec["fetched_utc"] = dt.datetime.now(dt.timezone.utc).isoformat()
    rec["words"] = len(rec.get("text", "").split())
    (d / f"{wid}.json").write_text(json.dumps(rec, ensure_ascii=False, indent=1))
    print(source, wid, rec.get("title"), rec.get("revid"), rec.get("section"), rec["words"], flush=True)


def main():
    works = json.loads((HERE / "works.json").read_text())
    runtimes = {}
    for w in works:
        wid = w["id"]
        if w.get("en"):
            if have("en_cur", wid):  # resumable: never refetch a frozen record
                cur = json.loads((OUT / "en_cur" / f"{wid}.json").read_text())
            else:
                cur = plot_section("en.wikipedia.org", EN_SECTIONS, page=w["en"])
                cur.update(rev_meta("en.wikipedia.org", cur["revid"]), host="en.wikipedia.org", source="en_cur")
                save("en_cur", wid, cur)
            oid = None if have("en_old", wid) else old_revid("en.wikipedia.org", cur["title"], OLD_DATE)
            if oid:
                old = plot_section("en.wikipedia.org", EN_SECTIONS, oldid=oid)
                if old and old["text"]:
                    old.update(rev_meta("en.wikipedia.org", oid), host="en.wikipedia.org", source="en_old",
                               old_date=OLD_DATE)
                    save("en_old", wid, old)
        if w["medium"] == "tv" and not have("en_list", wid):
            for lp in w["lists"]:
                rec = episode_summary("en.wikipedia.org", lp, w["episode"])
                if rec and rec["text"]:
                    rec.update(rev_meta("en.wikipedia.org", rec["revid"]), host="en.wikipedia.org", source="en_list")
                    save("en_list", wid, rec)
                    break
            else:
                print("NO LIST SUMMARY", wid)
        if w.get("de") and not have("de_cur", wid):
            de = plot_section("de.wikipedia.org", DE_SECTIONS, page=w["de"])
            if de and de["text"]:
                de.update(rev_meta("de.wikipedia.org", de["revid"]), host="de.wikipedia.org", source="de_cur")
                save("de_cur", wid, de)
            else:
                print("NO DE PLOT", wid, de and de.get("title"))
        if w["medium"] in ("tv", "film"):
            page = w.get("en") or None
            rt = wikidata_runtime("en.wikipedia.org", page) if page else None
            if rt and rt["minutes_all"]:
                rt["minutes"] = min(rt["minutes_all"])  # theatrical cut when Wikidata also lists an extended cut
                rt["method"] = "wikidata P2047"
            if w["medium"] == "tv" and not (rt or {}).get("minutes"):
                rt = wikidata_episode_runtime(w["episode"], w["label"].split(":")[0])
                if rt and rt.get("minutes"):
                    rt["method"] = "wikidata P2047 (episode item)"
            if w["medium"] == "tv" and not (rt or {}).get("minutes"):
                for pg in ([page] if page else []) + [w["series"]]:
                    ib = infobox_runtime("en.wikipedia.org", pg)
                    if ib:
                        rt = {**ib, "method": "episode infobox" if pg == page else "series infobox (nominal episode length)"}
                        break
            if w.get("runtime_override"):
                rt = {**(rt or {}), "minutes": w["runtime_override"]["minutes"],
                      "method": "manual reading of the infobox field: " + w["runtime_override"]["note"]}
            runtimes[wid] = rt
    (OUT / "runtimes.json").write_text(json.dumps(runtimes, indent=1))
    manifest = {"fetched_utc": dt.datetime.now(dt.timezone.utc).isoformat(), "old_date": OLD_DATE,
                "licence": "Wikipedia text CC BY-SA 4.0; Wikidata CC0", "files": {}}
    for f in sorted(OUT.rglob("*.json")):
        if f.name != "manifest.json":
            manifest["files"][str(f.relative_to(OUT))] = hashlib.sha256(f.read_bytes()).hexdigest()
    (OUT / "manifest.json").write_text(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
