"""Narrative graphs from coded summaries: events, dependencies, setups, payoffs and the derived measures.

A coded summary is a finite sequence of events e_1..e_n (generators of the path category of a linear
fabula), a set of dependency arcs (i -> j, i < j), and a set of setups (s, q, p) where event s opens
question q and p is the index of the event that answers it, or None. The question functor F_q sends the
path from the initial to the final state to an arrow of the three-element order unraised < open < answered;
a setup is closed exactly when F_q of the whole path ends at "answered".
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field


@dataclass
class Coding:
    work_id: str
    source: str
    coder: str
    words: int
    events: list[dict]
    setups: list[dict]
    resolves_prior: list[str]
    text: str = ""
    invalid_setups: int = 0
    invalid_deps: int = 0
    anchors: list[int | None] = field(default_factory=list)

    @property
    def n_events(self) -> int:
        return len(self.events)

    def index(self) -> dict[str, int]:
        return {e["id"]: i for i, e in enumerate(self.events)}


def parse_result(raw: dict) -> dict:
    """Extract the JSON object from a claude CLI --output-format json record."""
    outer = json.loads(raw["stdout"])
    text = outer["result"]
    start, end = text.find("{"), text.rfind("}")
    if start < 0 or end < 0:
        raise ValueError("no JSON object in result")
    return json.loads(text[start:end + 1])


def normalise(s: str) -> str:
    s = s.lower().replace("’", "'").replace("‘", "'").replace("“", '"').replace("”", '"')
    return re.sub(r"\s+", " ", s).strip()


def anchor(text_norm: str, quote: str) -> int | None:
    """Character offset of the quote in the normalised text, or None if it is not found verbatim."""
    q = normalise(quote)
    if not q:
        return None
    pos = text_norm.find(q)
    return pos if pos >= 0 else None


def build(work_id: str, source: str, coder: str, text: str, parsed: dict) -> Coding:
    events = [e for e in parsed.get("events", []) if isinstance(e, dict) and e.get("id")]
    idx = {e["id"]: i for i, e in enumerate(events)}
    setups, invalid = [], 0
    for s in parsed.get("setups", []) or []:
        if not isinstance(s, dict) or s.get("event") not in idx:
            invalid += 1
            continue
        p = s.get("payoff")
        if p is not None and (p not in idx or idx[p] <= idx[s["event"]]):
            invalid += 1
            s = {**s, "payoff": None, "payoff_invalid": True}
        setups.append(s)
    bad_deps = 0
    for e in events:
        deps = []
        for d in e.get("depends_on", []) or []:
            if d in idx and idx[d] < idx[e["id"]]:
                deps.append(d)
            else:
                bad_deps += 1
        e["depends_on"] = deps
    tn = normalise(text)
    c = Coding(work_id, source, coder, len(text.split()), events, setups,
               [r for r in parsed.get("resolves_prior", []) or [] if r in idx], text=text,
               invalid_setups=invalid, invalid_deps=bad_deps)
    c.anchors = [anchor(tn, e.get("quote", "")) for e in events]
    return c


def measures(c: Coding) -> dict:
    n = c.n_events
    idx = c.index()
    n_setups = len(c.setups)
    paid = [s for s in c.setups if s.get("payoff") is not None]
    spans = [(idx[s["payoff"]] - idx[s["event"]]) / max(n - 1, 1) for s in paid]
    n_deps = sum(len(e["depends_on"]) for e in c.events)
    found = [a for a in c.anchors if a is not None]
    return {
        "words": c.words,
        "events": n,
        "events_per_100_words": 100.0 * n / c.words if c.words else None,
        "setups": n_setups,
        "payoffs": len(paid),
        "closure": len(paid) / n_setups if n_setups else None,
        "open_setups": n_setups - len(paid),
        "setups_per_event": n_setups / n if n else None,
        "resolves_prior": len(c.resolves_prior),
        "dependency_arcs": n_deps,
        "arcs_per_event": n_deps / n if n else None,
        "mean_payoff_span": sum(spans) / len(spans) if spans else None,
        "revelation_share": sum(1 for e in c.events if e.get("kind") == "revelation") / n if n else None,
        "anchor_rate": len(found) / n if n else None,
        "invalid_setups": c.invalid_setups,
        "invalid_dependencies": c.invalid_deps,
    }


def quote_tokens(q: str) -> set[str]:
    return set(re.findall(r"[a-zäöüß0-9']+", normalise(q)))


def match_events(a: Coding, b: Coding, threshold: float = 0.5) -> list[tuple[int, int]]:
    """Greedy one-to-one matching of events by quote-token Jaccard similarity (same text only)."""
    ta = [quote_tokens(e.get("quote", "")) for e in a.events]
    tb = [quote_tokens(e.get("quote", "")) for e in b.events]
    pairs = []
    for i, x in enumerate(ta):
        for j, y in enumerate(tb):
            if x and y:
                jac = len(x & y) / len(x | y)
                if jac >= threshold:
                    pairs.append((jac, i, j))
    pairs.sort(reverse=True)
    used_a, used_b, out = set(), set(), []
    for _, i, j in pairs:
        if i not in used_a and j not in used_b:
            used_a.add(i)
            used_b.add(j)
            out.append((i, j))
    return sorted(out)


def event_f1(a: Coding, b: Coding) -> dict:
    m = match_events(a, b)
    na, nb = a.n_events, b.n_events
    return {"matched": len(m), "n_a": na, "n_b": nb, "f1": 2 * len(m) / (na + nb) if na + nb else None}


def has_agent(event: dict, names: tuple[str, ...]) -> bool:
    agents = " | ".join(event.get("agents", []) or []).lower()
    return any(n in agents for n in names)
