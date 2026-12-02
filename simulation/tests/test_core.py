"""Unit tests for the narrative measures and statistics (run: uv run pytest -q)."""
import json
import sys
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from pdcore import narrative as nv  # noqa: E402
from pdcore import stats as st  # noqa: E402

TEXT = "Ann finds a key. Bob hides the map. Ann opens the door with the key. Bob leaves town."
PARSED = {
    "events": [
        {"id": "E1", "quote": "Ann finds a key", "kind": "action", "agents": ["Ann"], "depends_on": []},
        {"id": "E2", "quote": "Bob hides the map", "kind": "action", "agents": ["Bob"], "depends_on": ["E3"]},
        {"id": "E3", "quote": "Ann opens the door with the key", "kind": "action", "agents": ["Ann"], "depends_on": ["E1"]},
        {"id": "E4", "quote": "Bob leaves the city", "kind": "action", "agents": ["Bob"], "depends_on": []},
    ],
    "setups": [
        {"id": "S1", "event": "E1", "question": "What does the key open?", "payoff": "E3"},
        {"id": "S2", "event": "E2", "question": "Where is the map?", "payoff": None},
        {"id": "S3", "event": "E3", "question": "Backwards payoff", "payoff": "E1"},
        {"id": "S4", "event": "E9", "question": "Unknown event", "payoff": None},
    ],
    "resolves_prior": ["E4", "E7"],
}


def coding():
    return nv.build("w", "en_cur", "c", TEXT, json.loads(json.dumps(PARSED)))


def test_closure_counts_only_forward_payoffs():
    m = nv.measures(coding())
    assert m["events"] == 4
    assert m["setups"] == 3          # S4 dropped: unknown event
    assert m["payoffs"] == 1         # S3 payoff precedes its setup: treated as open and flagged
    assert abs(m["closure"] - 1 / 3) < 1e-12
    assert m["invalid_setups"] == 2
    assert m["resolves_prior"] == 1


def test_dependencies_must_point_backwards():
    m = nv.measures(coding())
    assert m["dependency_arcs"] == 1  # E3 <- E1 kept; E2 <- E3 points forward
    assert m["invalid_dependencies"] == 1


def test_anchor_and_density():
    m = nv.measures(coding())
    assert m["anchor_rate"] == 0.75   # "Bob leaves the city" is not verbatim
    assert abs(m["events_per_100_words"] - 100 * 4 / len(TEXT.split())) < 1e-12


def test_event_matching_is_one_to_one():
    a, b = coding(), coding()
    f = nv.event_f1(a, b)
    assert f["matched"] == 4 and f["f1"] == 1.0


def test_parse_result_extracts_object():
    raw = {"stdout": json.dumps({"result": "Here: {\"events\": [], \"setups\": []} done"})}
    assert nv.parse_result(raw) == {"events": [], "setups": []}


def test_spearman_and_ties():
    assert st.spearman([1, 2, 3, 4], [10, 20, 30, 40]) == 1.0
    assert np.allclose(st.rankdata([3, 1, 3, 2]), [3.5, 1, 3.5, 2])


def test_icc_perfect_and_offset():
    a = np.array([1.0, 2, 3, 4, 5])
    assert abs(st.icc_2_1(a, a) - 1) < 1e-12
    assert st.icc_2_1(a, a + 2) < 1      # absolute agreement penalises a constant offset


def test_icc_reference_value():
    # Shrout and Fleiss (1979) Table 2 data, judges 1 and 2 only; ICC(2,1) computed by hand from mean squares.
    j1 = [9, 6, 8, 7, 10, 6]
    j2 = [2, 1, 4, 1, 5, 2]
    y = np.column_stack([j1, j2]).astype(float)
    n, k = y.shape
    g = y.mean()
    msr = k * ((y.mean(1) - g) ** 2).sum() / (n - 1)
    msc = n * ((y.mean(0) - g) ** 2).sum() / (k - 1)
    mse = (((y - g) ** 2).sum() - msr * (n - 1) - msc * (k - 1)) / ((n - 1) * (k - 1))
    expected = (msr - mse) / (msr + (k - 1) * mse + k * (msc - mse) / n)
    assert abs(st.icc_2_1(j1, j2) - expected) < 1e-12


def test_within_slope_removes_group_means():
    g = [0, 0, 1, 1]
    x = [0.0, 1.0, 10.0, 11.0]
    y = [5.0, 7.0, -3.0, -1.0]
    assert abs(st.within_slope(g, x, y) - 2.0) < 1e-12
