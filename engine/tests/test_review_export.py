"""Export and analysis of three-way reviews (WEB-12, ENG-047)."""

from __future__ import annotations

import csv
import json

import pytest
from test_reviewdb import Client, a_set

from rdj import review_export as rx
from rdj.reviewdb import Store


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path)
    s.add_set(a_set(12))
    return s


def by_label(c, store):
    """{rule-1: "B", ...} for a client's session (the test may look; the browser may not)."""
    r = next(r for r in store.records() if r["session"]["session_id"] == c.sid)
    return {a["label"]: "ABC"[a["position"]] for a in r["arms"]}


def review(store, cid, who="ann", marks=None, hear="ABC", submit=True, **kw):
    c = Client(store, cid, who, **kw)
    if hear:
        c.hear(*hear)
    names = by_label(c, store)
    for label, on in (marks or {}).items():
        c.send("marks_changed", arm=c.arm(names[label]), marks=dict.fromkeys(on, True))
    if submit:
        c.send("submit")
    return c


def test_only_complete_blind_first_reviews_count(store):
    review(store, "cmp000", marks={"rule-3": ["best"]})
    review(store, "cmp001", hear="AB")
    review(store, "cmp002", submit=False)
    review(store, "cmp003", synthetic=True)
    c = Client(store, "cmp004")
    c.send("skip")
    again = review(store, "cmp005")
    again.send("reveal")
    again.view = store.open("cmp005", "ann", again=True)
    again.sid = again.view["session_id"]
    again.hear()
    again.send("submit")
    rows = rx.reviews(store.records())
    assert [r["excluded"] for r in rows] == [
        [],
        ["partial"],
        ["draft"],
        ["synthetic"],
        ["skipped", "partial"],
        [],
        ["repeat"],
    ]
    assert [r["eligible"] for r in rows].count(True) == 2


def test_hearts_give_one_unit_of_evidence_per_review(store):
    review(store, "cmp000", marks={"rule-3": ["best"], "rule-1": ["best", "bad"]})
    review(store, "cmp001", marks={"rule-3": ["best"]})
    review(store, "cmp002")
    review(store, "cmp003", marks={f"rule-{i}": ["best"] for i in (1, 2, 3)})
    rows = rx.reviews(store.records())
    got = [[(e["winner"], e["loser"], e["weight"]) for e in rx.edges(r)] for r in rows]
    assert sorted(got[0]) == [("rule-1", "rule-2", 0.5), ("rule-3", "rule-2", 0.5)]
    assert sorted(got[1]) == [("rule-3", "rule-1", 0.5), ("rule-3", "rule-2", 0.5)]
    assert got[2] == got[3] == []


def test_the_first_blind_marks_are_the_evidence(store):
    c = review(store, "cmp000", marks={"rule-3": ["good"]})
    c.send("reveal")
    c.send("marks_changed", arm=c.arm(by_label(c, store)["rule-3"]), marks={"good": False})
    row = rx.reviews(store.records())[0]
    arm = next(a for a in row["arms"] if a["label"] == "rule-3")
    assert arm["marks"]["good"] and row["eligible"] and row["edited_unblinded"]


def test_equal_sound_gives_no_preference(tmp_path):
    data = a_set(1)
    data["comparisons"][0]["arms"][1]["same_as"] = "rule-1"
    s = Store(tmp_path)
    s.add_set(data)
    review(s, "cmp000", marks={"rule-1": ["best"]})
    got = rx.edges(rx.reviews(s.records())[0])
    assert [(e["winner"], e["loser"], e["weight"]) for e in got] == [("rule-1", "rule-3", 1.0)]


def test_analysis_keeps_marks_apart(store):
    review(store, "cmp000", marks={"rule-1": ["bad", "best"], "rule-2": ["bad"], "rule-3": ["bad"]})
    review(store, "cmp001", marks={"rule-3": ["good", "bad"], "rule-1": ["good"]})
    review(store, "cmp002", who="bob")
    got = rx.analyze(rx.reviews(store.records()))
    one = got["versions"]["rule-1"]
    assert (one["shown"], one["good"], one["bad"], one["best"]) == (3, 1, 1, 1)
    assert one["rejected_favorite"] == 1 and got["versions"]["rule-3"]["mixed"] == 1
    assert got["all_rejected"] == 1 and got["eligible"] == 3
    assert got["hearts_per_review"] == {"0": 2, "1": 1}
    text = rx.markdown(got)
    assert "rule-3" in text and "not arena votes" in text


def test_export_has_no_private_text_and_counts_come_back(store, tmp_path):
    c = review(store, "cmp000", "zelda", marks={"rule-3": ["best", "good"]}, submit=False)
    c.send("note_changed", text="=SUM(hidden thoughts)")
    c.send("bookmark_added", arm=c.arm("A"), id="b1", at_ms=31000, reason="bass")
    c.send("submit")
    review(store, "cmp001", who="bobby", hear="A")
    out = rx.export(store, tmp_path / "out")
    assert {p.name for p in out.iterdir()} == {
        "manifest.json",
        "comparisons.jsonl",
        "events.jsonl",
        "reviews.jsonl",
        "clips.csv",
        "report.md",
    }
    text = "".join(p.read_text(encoding="utf-8") for p in out.iterdir())
    for private in ("hidden", "zelda", "bobby", "Song A0", ".flac", str(tmp_path), c.arm("A")):
        assert private not in text
    rows = [json.loads(x) for x in (out / "reviews.jsonl").read_text("utf-8").splitlines()]
    assert rows[0]["bookmarks"][0]["from_event_ms"] == 1000
    with (out / "clips.csv").open(encoding="utf-8", newline="") as fh:
        assert len(list(csv.DictReader(fh))) == 6
    fresh = Store(tmp_path / "fresh")
    assert rx.reimport(out, fresh) == 2
    a, b = (rx.analyze(rx.reviews(s.records())) for s in (store, fresh))
    assert len(a.pop("reviewers")) == len(b.pop("reviewers"))
    assert a == b
    with pytest.raises(FileExistsError):
        rx.export(store, tmp_path / "out")


def test_a_changed_export_is_refused(store, tmp_path):
    review(store, "cmp000")
    out = rx.export(store, tmp_path / "out")
    assert len(rx.load(out)) == 1
    with (out / "reviews.jsonl").open("a", encoding="utf-8") as fh:
        fh.write("{}\n")
    with pytest.raises(rx.BadExport, match="changed"):
        rx.load(out)
    with pytest.raises(rx.BadExport):
        rx.load(tmp_path)


def test_notes_are_exported_only_when_asked_and_escaped(store, tmp_path):
    c = Client(store)
    c.send("note_changed", arm=c.arm("A"), text="=1+1")
    out = rx.export(store, tmp_path / "out", include_notes=True)
    assert "'=1+1" in (out / "clips.csv").read_text("utf-8")
    assert '"=1+1"' in (out / "reviews.jsonl").read_text("utf-8")


def test_export_can_be_limited_to_a_set(store, tmp_path):
    other = a_set(1, name="other")
    other["comparisons"][0]["comparison_id"] = "zzz"
    store.add_set(other)
    review(store, "cmp000")
    review(store, "zzz")
    out = rx.export(store, tmp_path / "o", set_name="other")
    assert len((out / "reviews.jsonl").read_text("utf-8").splitlines()) == 1
