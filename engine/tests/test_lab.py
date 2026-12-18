"""Experiment root (ENG-042): the snapshot, immutable runs and the baseline replay. Synthetic
library and audio only."""

from __future__ import annotations

import json

import pytest

pytest.importorskip("pedalboard")

import soundfile as sf  # noqa: E402
from test_planner import INTL, _store  # noqa: E402
from test_render import SR, clicks  # noqa: E402

from rdj import lab, planner, render, replay  # noqa: E402
from rdj.store import Library, sha256_file  # noqa: E402


def make_source(root):
    """A source library with two analyzed tracks, stems files and their songs."""
    lib = Library(root / "library")
    songs = root / "songs"
    songs.mkdir(parents=True)
    for tid, freq in (("A1", 220.0), ("B2", 330.0)):
        _store(lib, tid)
        rec = lib.load_track(tid)
        rec["primary_source"]["path"] = f"{tid}.wav"
        lib.save_track(rec)
        sf.write(songs / f"{tid}.wav", clicks(120.0, 70.0, freq=freq).T, SR)
        stems = lib.track_dir(tid) / "stems"
        stems.mkdir()
        (stems / "vocals.opus").write_bytes(b"v" + tid.encode())
        (stems / "instrumental.opus").write_bytes(b"i" + tid.encode())
    return lib, songs


def tree(root):
    return {p.relative_to(root).as_posix(): sha256_file(p) for p in root.rglob("*") if p.is_file()}


# --------------------------------------------------------------------------- snapshot


def test_snapshot_copies_analysis_and_leaves_the_source_untouched(tmp_path):
    src, _ = make_source(tmp_path / "src")
    (src.root / "A1" / "overrides.json").write_text('{"bpm": 120.0}')
    before = tree(src.root)
    snap = lab.prepare(src.root, tmp_path / "lab", stems_for=["A1"])
    assert tree(src.root) == before
    dest = tmp_path / "lab" / "library"
    assert json.loads((dest / "A1" / "overrides.json").read_text()) == {"bpm": 120.0}
    assert (dest / "A1" / "analysis" / "beats.json").read_bytes() == (
        src.root / "A1" / "analysis" / "beats.json"
    ).read_bytes()
    assert (dest / "A1" / "stems" / "vocals.opus").exists()
    assert not (dest / "B2" / "stems").exists()  # fetched on demand
    assert snap["files"]["A1/track.json"]["sha256"] == before["A1/track.json"]


def test_a_second_prepare_keeps_the_snapshot_and_reports_source_changes(tmp_path):
    src, _ = make_source(tmp_path / "src")
    first = lab.prepare(src.root, tmp_path / "lab")
    (src.root / "A1" / "overrides.json").write_text('{"bpm": 90.0}')
    (src.root / "A1" / "track.json").write_text("{}")
    second = lab.prepare(src.root, tmp_path / "lab")
    assert second["digest"] == first["digest"]
    assert set(second["source_changes"]) == {"A1/track.json", "A1/overrides.json"}
    assert json.loads((tmp_path / "lab/library/A1/track.json").read_text())["track_id"] == "A1"


def test_a_damaged_snapshot_is_refused(tmp_path):
    src, _ = make_source(tmp_path / "src")
    lab.prepare(src.root, tmp_path / "lab")
    (tmp_path / "lab" / "library" / "A1" / "track.json").write_text("{}")
    with pytest.raises(lab.SnapshotError, match="A1/track.json"):
        lab.prepare(src.root, tmp_path / "lab")


def test_the_lab_may_not_sit_inside_the_source(tmp_path):
    src, _ = make_source(tmp_path / "src")
    with pytest.raises(lab.SnapshotError, match="separate"):
        lab.prepare(src.root, src.root / "lab")
    with pytest.raises(lab.SnapshotError, match="separate"):
        lab.prepare(src.root, src.root.parent)


def test_stems_are_fetched_once_from_the_recorded_source(tmp_path):
    src, _ = make_source(tmp_path / "src")
    lab.prepare(src.root, tmp_path / "lab")
    got = lab.ensure_stems(tmp_path / "lab", "B2")
    assert {p.name for p in got} == {"vocals.opus", "instrumental.opus"}
    assert lab.ensure_stems(tmp_path / "lab", "B2") == got
    assert lab.ensure_stems(tmp_path / "lab", "nope") == []


# --------------------------------------------------------------------------- runs


def test_a_run_is_keyed_by_its_inputs_and_resumes_only_verified_files(tmp_path):
    run = lab.Run(tmp_path, "demo", {"seed": 1})
    assert lab.Run(tmp_path, "demo", {"seed": 1}).dir == run.dir
    assert lab.Run(tmp_path, "demo", {"seed": 2}).dir != run.dir
    run.put_json("x.json", {"a": 1})
    assert not run.complete()  # no manifest yet
    run.finish({"n": 1})
    again = lab.Run(tmp_path, "demo", {"seed": 1})
    assert again.complete() and again.manifest()["summary"] == {"n": 1}
    (run.dir / "x.json").write_text("{}")
    assert not again.has("x.json") and not again.complete()


# --------------------------------------------------------------------------- replay


def listening(lib, songs):
    """One archived preview with its sidecar, as scripts/listening_set.py writes them."""
    views = {t: planner.load_view(lib, t, {t: INTL}) for t in ("A1", "B2")}
    plan = planner.plan_pair(views["A1"], views["B2"])[0]
    recs = {t: lib.load_track(t) for t in views}
    da, db = (
        render.load_deck(songs, recs[t], views[t].bpm, views[t].lufs, views[t].stamps)
        for t in ("A1", "B2")
    )
    r = render.render(plan, da, db)
    out = lib.root / "_listening" / "20260101"
    extra = {"kind": "preview", "context_s": 4.0}
    render.write_wav(out / "01-x.wav", plan, r, r.preview(da, db, 4.0), extra)
    (out / "list.csv").write_text("n,file,kind,a,b\n1,01-x.wav,engine pick,A,B\n")
    return plan


def test_replay_recovers_ids_and_samples(tmp_path):
    lib, songs = make_source(tmp_path / "src")
    plan = listening(lib, songs)
    rep = replay.listening(lib, songs, "20260101", tmp_path / "out", audio=["01"])
    row = rep["rows"][0]
    assert row["saved_id"] == row["recomputed_id"] == plan.plan_id
    assert row["rank"] == 1 and row["pcm_identical"] is True
    assert rep["summary"] == {
        "sidecars": 1,
        "ids_recovered": 1,
        "ids_replanned": 1,
        "pcm_checked": 1,
        "pcm_identical": 1,
    }


def test_replay_isolates_a_divergent_sample(tmp_path):
    lib, songs = make_source(tmp_path / "src")
    listening(lib, songs)
    wav = lib.root / "_listening" / "20260101" / "01-x.wav"
    x, sr = sf.read(str(wav), dtype="int16")
    x[1000, 0] += 5
    sf.write(str(wav), x, sr, subtype="PCM_16")
    row = replay.listening(lib, songs, "20260101", tmp_path / "out", audio=["01"])["rows"][0]
    assert row["pcm_identical"] is False
    assert row["pcm_first_diff"] == 1000 and row["pcm_max_diff"] == 5
    # the replay never overwrites the archive
    assert sf.read(str(wav), dtype="int16")[0][1000, 0] == x[1000, 0]


def test_reel_coverage_counts_joint_hits():
    from test_planner import view

    a, b = view("A"), view("B")
    best = planner.plan_pair(a, b, version="rule-2")[0]
    near = lambda t: (t - 0.1, t + 0.1)  # noqa: E731
    row = {
        "a": "A",
        "b": "B",
        "a_window": near(best.exit.time_s),
        "b_window": near(best.entry.time_s),
    }
    off_grid = {**row, "a_window": near(a.downbeats[21]), "b_window": near(b.downbeats[3])}
    missing = {**row, "a": "gone"}
    c = replay.reel_coverage([row, off_grid, missing], {"A": a, "B": b})
    assert c["usable"] == 2 and c["pairs"] == 1 and c["components"] == 1
    assert c["joint"]["top1"] == 1 and c["joint"]["any"] == 1
    assert c["geometry"]["0"] == 1 and c["geometry"]["all"] == 2
