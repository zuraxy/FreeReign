"""The listening room's record (ENG-043): nothing lost, nothing doubled, nothing given away."""

from __future__ import annotations

import itertools
import json
import random
import sqlite3

import pytest

from rdj import reviewdb
from rdj.reviewdb import BadEvent, Conflict, NotFound, Store


def arm(label, sha, available=True, same_as=None):
    if not available:
        return {"label": label, "available": False, "reason": "too little music"}
    return {
        "label": label,
        "available": True,
        "reason": None,
        "same_as": same_as,
        "plan_id": sha[:8],
        "plan": {"plan_id": sha[:8], "why": f"secret {label}", "move": "cut", "features": {}},
        "diagnostics": {"faults": {"low_hole": 2}, "unverified": [], "version": "1"},
        "critic": {"version": "3", "faults": [], "score": 1.0},
        "clip": {
            "file": f"{sha}.flac",
            "sha256": sha,
            "samples": 44100 * 60,
            "duration_ms": 60000,
            "lufs": -16.0,
            "true_peak_db": -1.5,
        },
    }


def a_set(n=1, missing=0, name="t"):
    return {
        "set": name,
        "created": "2026-12-16T00:00:00Z",
        "cohort": "development",
        "comparisons": [
            {
                "comparison_id": f"cmp{i:03d}",
                "mode": "versions",
                "name": f"hint-{i}",
                "question": "a telling question",
                "status": "ready",
                "a": f"a{i}",
                "b": f"b{i}",
                "a_label": f"Song A{i}",
                "b_label": f"Song B{i}",
                "event_ms": 30000,
                "duration_ms": 60000,
                "required_ms": [10000, 50000],
                "arms": [
                    arm(v, f"{i:02d}{k}" * 8, available=k >= missing)
                    for k, v in enumerate(("rule-1", "rule-2", "rule-3"))
                ],
            }
            for i in range(n)
        ],
    }


@pytest.fixture
def store(tmp_path):
    s = Store(tmp_path)
    s.add_set(a_set(12))
    return s


class Client:
    """A browser: knows the revision it last saw and numbers its events."""

    count = itertools.count()

    def __init__(self, store, cid="cmp000", who="ann", **kw):
        self.store = store
        self.view = store.open(cid, who, **kw)
        self.sid = self.view["session_id"]

    def arm(self, name="A"):
        return next(a["arm"] for a in self.view["arms"] if a["name"] == name)

    def send(self, kind, **p):
        e = {"event_id": f"evt-{next(self.count):05d}", "type": kind, **p}
        if kind not in reviewdb.ADDS:
            e.setdefault("expected_revision", self.view["revision"])
        self.view = self.store.event(self.sid, e)
        return e

    def hear(self, *names, lo=10000, hi=50000):
        for x in names or "ABC":
            self.send("play_interval", arm=self.arm(x), start_ms=lo, end_ms=hi, wall_ms=hi - lo)


# --------------------------------------------------------------------------- marks


@pytest.mark.parametrize("marks", list(itertools.product([False, True], repeat=3)))
def test_every_combination_of_marks_is_valid(store, marks):
    c = Client(store)
    want = dict(zip(reviewdb.MARKS, marks, strict=True))
    c.send("marks_changed", arm=c.arm(), marks=want)
    assert c.view["state"]["arms"][c.arm()]["marks"] == want


def test_marks_never_touch_each_other_or_other_versions(store):
    c = Client(store)
    for name in "ABC":
        c.send("marks_changed", arm=c.arm(name), marks={"best": True})
    c.send("marks_changed", arm=c.arm("A"), marks={"bad": True})
    c.send("marks_changed", arm=c.arm("A"), marks={"good": True})
    got = {n: c.view["state"]["arms"][c.arm(n)]["marks"] for n in "ABC"}
    assert got["A"] == {"bad": True, "good": True, "best": True}
    assert got["B"] == got["C"] == {"bad": False, "good": False, "best": True}


# --------------------------------------------------------------------------- saved for good


def test_everything_is_there_after_a_restart(store, tmp_path):
    c = Client(store)
    c.hear("A", lo=0, hi=8000)
    c.send("marks_changed", arm=c.arm("B"), marks={"bad": True, "best": True})
    c.send("reasons_changed", arm=c.arm("B"), reasons=["bass", "double_beat"])
    c.send("bookmark_added", arm=c.arm("A"), id="b1", at_ms=19420, reason="missing_beat")
    c.send("note_changed", arm=c.arm("A"), text="late")
    c.send("note_changed", text="both fine")
    c.send("pair_fit_changed", fit="no")
    c.send("position_changed", arm=c.arm("C"), at_ms=1234)
    again = Store(tmp_path).open("cmp000", "ann")
    assert again == c.view
    s = again["state"]
    assert s["active"] == c.arm("C") and s["position_ms"] == 1234
    assert s["bookmarks"] == [
        {"id": "b1", "arm": c.arm("A"), "at_ms": 19420, "reason": "missing_beat"}
    ]


def test_the_same_event_twice_counts_once(store):
    c = Client(store)
    e = c.send("marks_changed", arm=c.arm(), marks={"good": True})
    rev = c.view["revision"]
    again = store.event(c.sid, e)
    assert again["repeated"] and again["revision"] == rev
    with pytest.raises(Conflict):
        store.event(c.sid, e | {"marks": {"good": False}})


def test_a_stale_tab_is_refused_and_gets_the_current_state(store):
    one, two = Client(store), Client(store)
    one.send("marks_changed", arm=one.arm(), marks={"good": True})
    with pytest.raises(Conflict) as e:
        two.send("marks_changed", arm=two.arm(), marks={"bad": True})
    assert e.value.current["state"]["arms"][one.arm()]["marks"]["good"]
    assert not e.value.current["state"]["arms"][one.arm()]["marks"]["bad"]


def test_playback_does_not_conflict_with_edits(store):
    one, two = Client(store), Client(store)
    one.hear("A")
    two.send("marks_changed", arm=two.arm(), marks={"good": True})
    assert two.view["revision"] == 1


def test_a_failed_write_leaves_nothing_behind(store):
    c = Client(store)
    before = store.session(c.sid)
    for bad in (
        {"type": "marks_changed", "arm": "someone-else", "marks": {"good": True}},
        {"type": "marks_changed", "arm": c.arm(), "marks": {"loved": True}},
        {"type": "marks_changed", "arm": c.arm(), "marks": {"good": "yes"}},
        {"type": "reasons_changed", "arm": c.arm(), "reasons": ["boring"]},
        {"type": "bookmark_added", "arm": c.arm(), "id": "x", "at_ms": 99999},
        {"type": "erase"},
        {"type": None},
    ):
        with pytest.raises(BadEvent):
            store.event(c.sid, {"event_id": "evt-bad-1", "expected_revision": 0, **bad})
    assert store.session(c.sid) == before


# --------------------------------------------------------------------------- listening


def test_played_stretches_merge_and_count_toward_the_required_part(store):
    c = Client(store)
    a = c.arm("A")
    c.hear("A", lo=10000, hi=20000)
    c.hear("A", lo=20020, hi=30000)
    c.hear("A", lo=15000, hi=25000)
    got = c.view["state"]["arms"][a]
    assert got["played"] == [[10000, 30000]] and got["coverage"] == 0.5 and not got["heard"]
    c.hear("A", lo=30000, hi=50000)
    assert c.view["state"]["arms"][a]["heard"] and not c.view["state"]["complete"]
    c.hear("B", "C")
    assert c.view["state"]["complete"]


def test_a_seek_is_not_listening(store):
    c = Client(store)
    with pytest.raises(BadEvent, match="more was reported"):
        c.send("play_interval", arm=c.arm(), start_ms=0, end_ms=59000, wall_ms=900)
    with pytest.raises(BadEvent):
        c.send("play_interval", arm=c.arm(), start_ms=5000, end_ms=5000, wall_ms=0)


# --------------------------------------------------------------------------- submitting


def test_untouched_blank_skipped_and_marked_are_four_different_things(store):
    rows = [Client(store, f"cmp{i:03d}") for i in range(4)]
    rows[1].send("submit")
    rows[2].send("skip")
    rows[3].send("marks_changed", arm=rows[3].arm(), marks={"bad": True})
    rows[3].send("submit")
    got = [r.view["state"]["status"] for r in rows]
    assert got == ["draft", "submitted_blank", "skipped", "completed"]
    listed = {x["comparison_id"]: x["status"] for x in store.comparisons("ann")}
    assert listed["cmp002"] == "skipped" and listed["cmp011"] == "new"


def test_a_skipped_review_can_be_taken_up_again(store):
    c = Client(store)
    c.send("skip")
    c.send("marks_changed", arm=c.arm(), marks={"good": True})
    assert c.view["state"]["status"] == "draft"


def test_the_first_submission_is_kept_and_later_edits_are_unblinded(store):
    c = Client(store)
    c.send("marks_changed", arm=c.arm("A"), marks={"good": True})
    c.send("submit")
    with pytest.raises(BadEvent):
        c.send("submit")
    c.send("reveal")
    assert not c.view["state"]["edited_unblinded"]
    c.send("marks_changed", arm=c.arm("A"), marks={"good": False, "bad": True})
    assert c.view["state"]["edited_unblinded"]
    kept = store.records()[0]["submission"]["state"]
    assert kept["arms"][c.arm("A")]["marks"]["good"] and not kept["revealed"]


def test_another_take_needs_a_finished_one(store):
    c = Client(store)
    assert store.open("cmp000", "ann", again=True)["session_id"] == c.sid
    c.send("submit")
    second = store.open("cmp000", "ann", again=True)
    assert second["session_id"] != c.sid and second["take"] == 2


# --------------------------------------------------------------------------- blind


def test_nothing_tells_the_versions_apart_before_the_reveal(store):
    c = Client(store)
    c.send("marks_changed", arm=c.arm(), marks={"good": True})
    hidden = json.dumps([c.view, store.comparisons("ann")])
    for secret in ("rule-", "secret", "hint", "telling", ".flac", "low_hole", '"a0"', "slot"):
        assert secret not in hidden
    with pytest.raises(BadEvent, match="submit first"):
        c.send("reveal")
    c.send("submit")
    assert "rule-" not in json.dumps(c.view) and c.view["question"] == "a telling question"
    c.send("reveal")
    assert {a["reveal"]["label"] for a in c.view["arms"]} == {"rule-1", "rule-2", "rule-3"}


def test_orders_are_balanced_per_reviewer_and_kept(store):
    for i in range(12):
        store.open(f"cmp{i:03d}", "ann", rng=random.Random(i))
    orders, firsts = {}, {}
    for r in store.records():
        key = tuple(a["label"] for a in r["arms"])
        orders[key] = orders.get(key, 0) + 1
        k = next(a["position"] for a in r["arms"] if a["suggested_first"])
        firsts[k] = firsts.get(k, 0) + 1
    assert len(orders) == 6 and set(orders.values()) == {2}
    assert set(firsts.values()) == {4}
    assert store.open("cmp003", "ann") == store.open("cmp003", "ann")


def test_reviewers_are_kept_apart(store):
    ann, bob = Client(store, who="ann"), Client(store, who="bob")
    ann.send("marks_changed", arm=ann.arm(), marks={"best": True})
    assert bob.sid != ann.sid
    assert not any(a["marks"]["best"] for a in store.session(bob.sid)["state"]["arms"].values())
    with pytest.raises(BadEvent):
        bob.send("marks_changed", arm=ann.arm(), marks={"best": True})
    for name in ("", "Ann Smith", "a@b.c", "../x"):
        with pytest.raises(BadEvent):
            store.open("cmp000", name)


def test_media_tokens_lead_to_their_clip_only(store):
    c = Client(store)
    files = {store.media(a["arm"]) for a in c.view["arms"]}
    assert len(files) == 3 and all(f.endswith(".flac") for f in files)
    assert store.media("../../etc/passwd") is None and store.media("") is None


def test_a_missing_version_stays_visible(tmp_path):
    s = Store(tmp_path)
    s.add_set(a_set(1, missing=1))
    c = Client(s)
    gone = [a for a in c.view["arms"] if not a["available"]]
    assert len(gone) == 1 and gone[0]["media_url"] is None and not gone[0]["suggested_first"]
    c.hear(*[a["name"] for a in c.view["arms"] if a["available"]])
    assert not c.view["state"]["complete"]
    s2 = Store(tmp_path / "two")
    s2.add_set(a_set(1, missing=2))
    with pytest.raises(Conflict):
        s2.open("cmp000", "ann")


# --------------------------------------------------------------------------- database


def test_adding_a_set_again_changes_nothing(store):
    assert store.add_set(a_set(12)) == 0
    assert store.add_set(a_set(13)) == 1


def test_a_database_from_a_newer_version_is_left_alone(store, tmp_path):
    db = sqlite3.connect(store.path)
    assert [r[0] for r in db.execute("SELECT version FROM schema_migrations")] == [1]
    db.execute("INSERT INTO schema_migrations VALUES (99, 'later')")
    db.commit()
    db.close()
    with pytest.raises(RuntimeError, match="newer"):
        Store(tmp_path)


def test_backup_can_be_opened(store, tmp_path):
    c = Client(store)
    c.send("marks_changed", arm=c.arm(), marks={"good": True})
    store.backup(tmp_path / "copy" / reviewdb.DB_NAME)
    assert Store(tmp_path / "copy").session(c.sid) == store.session(c.sid)


def test_jobs_are_shared_resumed_and_given_up(store):
    j = store.add_job("x", "y")
    assert store.add_job("x", "y")["job_id"] == j["job_id"]
    assert store.next_job()["job_id"] == j["job_id"] and store.next_job() is None
    store.recover_jobs()
    assert store.job(j["job_id"])["status"] == "queued"
    store.next_job()
    store.recover_jobs()
    assert store.job(j["job_id"])["status"] == "failed"
    with pytest.raises(NotFound):
        store.job("nope")
