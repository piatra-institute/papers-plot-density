"""Code events and setup-payoff pairs in the frozen summaries with the `claude` CLI (run separately).

Each summary is sent once per (model, pass) non-interactively: pinned model, fixed system prompt,
no tools, no session persistence, stdin closed (< /dev/null). The raw CLI JSON output is frozen under
data/coding/<model>__<pass>/<source>/<work_id>.json with the prompt's SHA-256, the summary's SHA-256,
the CLI version and timestamps. run_all.py refuses a response whose summary hash does not match.

Usage:
    uv run python code_events.py --model claude-opus-5-5 --sources en_cur en_list en_old de_cur
    uv run python code_events.py --model claude-sonnet-5-5 --sources en_cur
    uv run python code_events.py --model claude-opus-5-5 --pass retest --sources en_cur --only <ids>
"""
from __future__ import annotations

import argparse
import concurrent.futures as cf
import datetime as dt
import hashlib
import json
import subprocess
import tempfile
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
CORPUS = HERE / "data" / "corpus"
EFFORT = "low"
MAX_CALLS = 300

SYSTEM_PROMPT = (
    "You are a careful annotator of narrative structure. You apply the codebook you are given exactly, "
    "you use only the text provided, and you reply with a single JSON object and nothing else."
)

CODEBOOK = """CODEBOOK

You will annotate a plot summary of a {medium_name}. The summary may be in English or German; annotate it in the same way and write the JSON field values (except quotes) in English.

1. EVENTS. An event is a single occurrence, narrated in the summary, that changes the story world: an action with an outcome; a decision that is acted on or announced; a discovery or revelation that changes what a character, or the reader, knows; or a change in a relationship, in possession, in physical state, in location when it matters, or in life or death.
   - Count each distinct occurrence once, even if the summary mentions it twice.
   - Do not count standing descriptions, character traits, the narrator's commentary, or plans that are only described.
   - Backstory: if the summary simply reports what happened before the story begins, do not count it. If a character or the reader learns it during the story, the act of learning it is one event (kind "revelation").
   - A habitual or repeated activity summarized as a pattern counts as one event.
   For each event give:
   - "id": "E1", "E2", ... in the order the events appear in the summary;
   - "quote": 3 to 12 consecutive words copied exactly from the summary where the event is narrated;
   - "kind": one of "action", "revelation", "decision", "other";
   - "agents": the named characters who act in the event or are directly changed by it (at most 4, names as written);
   - "depends_on": ids of earlier-listed events without which this event would not happen or would happen differently (direct dependencies only, at most 3; [] if none).

2. SETUPS AND PAYOFFS. A setup is an event at which the summary opens a question that it leads the reader to expect will be answered later: a goal or plan announced; a threat, deadline or warning; a promise, vow or prophecy; an unexplained anomaly or mystery; a concealed identity or secret; an object, skill or rule introduced in a way that anticipates its later use.
   - Only list questions opened within this summary, not questions inherited from before it begins (for example, from earlier episodes or volumes).
   For each setup give:
   - "id": "S1", "S2", ...;
   - "event": the id of the event at which the question is opened;
   - "question": the open question, at most 15 words;
   - "payoff": the id of the later event that answers it (the goal is reached or definitively fails, the threat is carried out or averted, the mystery is explained, the secret is revealed), or null if the summary leaves it unanswered.

3. "resolves_prior": ids of events that answer a question opened before this summary begins ([] if none).

Reply with one JSON object of the form
{{"events": [{{"id": "E1", "quote": "...", "kind": "action", "agents": ["..."], "depends_on": []}}], "setups": [{{"id": "S1", "event": "E1", "question": "...", "payoff": "E5"}}], "resolves_prior": []}}

SUMMARY ({title})
<<<
{text}
>>>
"""

MEDIUM_NAMES = {"tv": "television episode", "film": "feature film", "prose": "work of prose fiction"}


def build_prompt(rec: dict, medium: str, label: str) -> str:
    return CODEBOOK.format(medium_name=MEDIUM_NAMES[medium], title=label, text=rec["text"])


def sha(s: str) -> str:
    return hashlib.sha256(s.encode("utf-8")).hexdigest()


def call(model: str, prompt: str, workdir: str, timeout: int = 1200) -> dict:
    cmd = ["claude", "-p", prompt, "--model", model, "--tools", "", "--system-prompt", SYSTEM_PROMPT,
           "--output-format", "json", "--no-session-persistence", "--setting-sources", "",
           "--strict-mcp-config", "--effort", EFFORT]
    t0 = time.time()
    proc = subprocess.run(cmd, cwd=workdir, stdin=subprocess.DEVNULL, capture_output=True, text=True,
                          timeout=timeout)
    return {"returncode": proc.returncode, "stdout": proc.stdout, "stderr": proc.stderr[-2000:],
            "wall_seconds": round(time.time() - t0, 2)}


def parses(rec: dict) -> bool:
    """True if the CLI record holds a JSON object with an events list (same extraction as the analysis)."""
    try:
        text = json.loads(rec["stdout"])["result"]
        obj = json.loads(text[text.find("{"):text.rfind("}") + 1])
        return isinstance(obj.get("events"), list)
    except Exception:  # noqa: BLE001
        return False


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--model", required=True)
    ap.add_argument("--pass", dest="pass_", default="main")
    ap.add_argument("--sources", nargs="+", required=True)
    ap.add_argument("--only", nargs="*", default=None)
    ap.add_argument("--workers", type=int, default=6)
    args = ap.parse_args()

    works = {w["id"]: w for w in json.loads((HERE / "works.json").read_text())}
    tag = f"{args.model}__{args.pass_}"
    out_root = HERE / "data" / "coding" / tag
    jobs = []
    for src in args.sources:
        for f in sorted((CORPUS / src).glob("*.json")):
            wid = f.stem
            if args.only and wid not in args.only:
                continue
            rec = json.loads(f.read_text())
            if not rec.get("text"):
                continue
            w = works[wid]
            prompt = build_prompt(rec, w["medium"], w["label"])
            jobs.append((src, wid, prompt, sha(rec["text"])))
    already = sum(1 for f in (HERE / "data" / "coding").rglob("*.json") if f.name != "manifest.json") \
        if (HERE / "data" / "coding").exists() else 0
    if already + len(jobs) > MAX_CALLS + 10:
        raise SystemExit(f"call budget exceeded: {already} existing + {len(jobs)} new")
    version = subprocess.run(["claude", "--version"], capture_output=True, text=True,
                             stdin=subprocess.DEVNULL).stdout.strip()
    workdir = tempfile.mkdtemp(prefix="plot-density-coding-")

    def run(job):
        src, wid, prompt, text_sha = job
        d = out_root / src
        d.mkdir(parents=True, exist_ok=True)
        path = d / f"{wid}.json"
        if path.exists():
            if parses(json.loads(path.read_text())):
                return path, "cached"
            k = 1
            while (d / f"{wid}.invalid-{k}.json").exists():
                k += 1
            path.rename(d / f"{wid}.invalid-{k}.json")  # keep the unparseable response frozen; recode once
        rec = None
        for attempt in range(1, 4):
            started = dt.datetime.now(dt.timezone.utc).isoformat()
            try:
                res = call(args.model, prompt, workdir)
            except subprocess.TimeoutExpired:
                res = {"returncode": -1, "stdout": "", "stderr": "timeout", "wall_seconds": None}
            rec = {"work_id": wid, "source": src, "model": args.model, "pass": args.pass_, "effort": EFFORT,
                   "cli": version, "prompt_sha256": sha(prompt), "text_sha256": text_sha,
                   "started_utc": started, "attempt": attempt, **res}
            if res["returncode"] == 0 and res["stdout"].strip():
                break
            time.sleep(5 * attempt)
        path.write_text(json.dumps(rec, ensure_ascii=False, indent=1))
        return path, rec["returncode"]

    t0 = time.time()
    done = 0
    with cf.ThreadPoolExecutor(max_workers=args.workers) as ex:
        for path, rc in ex.map(run, jobs):
            done += 1
            print(f"{done}/{len(jobs)} {path.parent.name}/{path.name} rc={rc} {time.time() - t0:.0f}s", flush=True)
    manifest_path = out_root / "manifest.json"
    manifest = json.loads(manifest_path.read_text()) if manifest_path.exists() else {"runs": []}
    manifest["runs"].append({
        "model": args.model, "pass": args.pass_, "effort": EFFORT, "cli": version, "sources": args.sources,
        "only": args.only, "system_prompt": SYSTEM_PROMPT, "codebook_sha256": sha(CODEBOOK),
        "flags": ["--tools", "", "--output-format", "json", "--no-session-persistence", "--setting-sources", "",
                  "--strict-mcp-config", "--effort", EFFORT],
        "n_jobs": len(jobs), "finished_utc": dt.datetime.now(dt.timezone.utc).isoformat(),
    })
    manifest_path.write_text(json.dumps(manifest, indent=1))


if __name__ == "__main__":
    main()
