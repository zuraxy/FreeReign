"""Runner resumability, staleness, failure isolation, and handover/merge, with a fake analyzer."""

from __future__ import annotations

import json

from rdj.analyzers.base import Analyzer, TrackContext
from rdj.handover import export_handover, merge_library
from rdj.ingest import ingest, select_tracks
from rdj.runner import RunLog, benchmark_sample, run_pass
from rdj.store import Library, Stamp


class FakeStems(Analyzer):
    name = "stems"
    version = "1"

    def __init__(self, model="m1", fail_ids=()):
        self.model = model
        self.fail_ids = set(fail_ids)
        self.calls: list[str] = []
        self.setups = 0

    def stamp(self, ctx: TrackContext) -> Stamp:
        return Stamp(self.name, self.version, self.model, ctx.source_hash, {})

    def setup(self, device):
        self.setups += 1

    def run(self, ctx):
        self.calls.append(ctx.track_id)
        if ctx.track_id in self.fail_ids:
            raise RuntimeError("boom")
        out = ctx.track_dir / "stems" / "vocals.opus"
        out.parent.mkdir(parents=True, exist_ok=True)
        out.write_bytes(b"opus")
        return {"artifacts": {"vocals": "stems/vocals.opus"}}


def _setup(songs):
    ingest(songs)
    lib = Library(songs.library_root)
    return lib, select_tracks(lib, "all"), RunLog(songs.runs_dir, "test")


def _quiet(_msg):
    pass


def test_resume_skips_fresh_and_reruns_on_model_change(songs):
    lib, tracks, log = _setup(songs)
    a = FakeStems()
    s1 = run_pass(a, tracks, lib, songs.songs_root, "cpu", log, echo=_quiet)
    assert (s1.done, s1.fresh) == (3, 0)

    b = FakeStems()
    s2 = run_pass(b, tracks, lib, songs.songs_root, "cpu", log, echo=_quiet)
    assert (s2.done, s2.fresh, b.setups) == (0, 3, 0)  # no model load when nothing to do

    c = FakeStems(model="m2")
    assert run_pass(c, tracks, lib, songs.songs_root, "cpu", log, echo=_quiet).done == 3


def test_missing_artifact_makes_result_stale(songs):
    lib, tracks, log = _setup(songs)
    run_pass(FakeStems(), tracks, lib, songs.songs_root, "cpu", log, echo=_quiet)
    (lib.track_dir(tracks[0]["track_id"]) / "stems" / "vocals.opus").unlink()
    again = FakeStems()
    run_pass(again, tracks, lib, songs.songs_root, "cpu", log, echo=_quiet)
    assert again.calls == [tracks[0]["track_id"]]


def test_failure_is_isolated_and_logged(songs):
    lib, tracks, log = _setup(songs)
    bad = tracks[1]["track_id"]
    s = run_pass(FakeStems(fail_ids={bad}), tracks, lib, songs.songs_root, "cpu", log, echo=_quiet)
    assert (s.done, s.failed) == (2, 1)
    assert lib.load_analysis(bad, "stems") is None
    assert '"status": "failed"' in log.path.read_text(encoding="utf-8")


def test_benchmark_sample_is_spread():
    tracks = [{"track_id": str(i)} for i in range(100)]
    assert [t["track_id"] for t in benchmark_sample(tracks, 4)] == ["0", "25", "50", "75"]
    assert len(benchmark_sample(tracks[:3], 10)) == 3


def test_handover_then_merge_round_trip(songs, tmp_path):
    # Main machine exports MVP audio; the GPU machine ingests it, analyzes, and the main machine merges.
    handover = tmp_path / "handover"
    r = export_handover(songs, handover, "mvp")
    assert (r.tracks, r.copied) == (2, 2)
    assert not (handover / "Roadtrip_Candidates" / "C.mp3").exists()

    from rdj.config import Paths

    friend = Paths(songs_root=handover, library_root=tmp_path / "friend-library")
    flib, ftracks, flog = _setup(friend)
    assert len(ftracks) == 2
    run_pass(FakeStems(), ftracks, flib, friend.songs_root, "cpu", flog, echo=_quiet)

    main_lib = Library(songs.library_root)
    ingest(songs)
    m = merge_library(friend.library_root, main_lib)
    assert (m.imported, m.hash_mismatch) == (2, 0)
    for t in ftracks:
        ctx = TrackContext(main_lib.load_track(t["track_id"]), main_lib, songs.songs_root)
        assert main_lib.is_fresh(ctx.track_id, FakeStems().stamp(ctx))
    assert merge_library(friend.library_root, main_lib).already_current == 2


def _friend_with_results(songs, tmp_path, change_b_audio=False):
    from rdj.config import Paths

    handover = tmp_path / "handover"
    export_handover(songs, handover, "mvp")
    if change_b_audio:
        (handover / "Night_Drive_Candidates" / "B.mp3").write_bytes(b"different bytes")
    friend = Paths(songs_root=handover, library_root=tmp_path / "friend-library")
    flib, ftracks, flog = _setup(friend)
    run_pass(FakeStems(), ftracks, flib, friend.songs_root, "cpu", flog, echo=_quiet)
    ingest(songs)
    return friend, flib, ftracks, Library(songs.library_root)


def _write_overrides(lib, track_id, data):
    path = lib.track_dir(track_id) / "overrides.json"
    path.write_text(json.dumps(data), encoding="utf-8")
    return path


def test_merge_carries_overrides_to_a_machine_without_them(songs, tmp_path):
    # The collaborator's lyrics corrections must reach the owner, or the owner's next run
    # would treat the corrected results as stale and redo them with auto-detection.
    friend, flib, ftracks, main_lib = _friend_with_results(songs, tmp_path)
    tid = ftracks[0]["track_id"]
    _write_overrides(flib, tid, {"lyrics_language": "en", "lyrics_note": "was nn"})
    m = merge_library(friend.library_root, main_lib)
    assert m.overrides_copied == 1
    assert main_lib.load_overrides(tid) == {"lyrics_language": "en", "lyrics_note": "was nn"}
    again = merge_library(friend.library_root, main_lib)
    assert (again.overrides_copied, again.overrides_same, again.overrides_kept_yours) == (0, 1, 0)


def test_merge_never_overwrites_existing_overrides(songs, tmp_path):
    friend, flib, ftracks, main_lib = _friend_with_results(songs, tmp_path)
    tid = ftracks[0]["track_id"]
    _write_overrides(flib, tid, {"lyrics_language": "en"})
    mine = _write_overrides(main_lib, tid, {"bpm": 128})
    before = mine.read_bytes()
    m = merge_library(friend.library_root, main_lib)
    assert (m.overrides_copied, m.overrides_kept_yours) == (0, 1)
    assert mine.read_bytes() == before
    assert any("overrides.json" in d and tid in d for d in m.details)


def test_merge_skips_overrides_for_different_audio(songs, tmp_path):
    friend, flib, ftracks, main_lib = _friend_with_results(songs, tmp_path, change_b_audio=True)
    b = next(t for t in ftracks if t["title"] == "Song B")["track_id"]
    _write_overrides(flib, b, {"bpm": 90})
    m = merge_library(friend.library_root, main_lib)
    assert (m.overrides_copied, m.overrides_other_audio) == (0, 1)
    assert main_lib.load_overrides(b) == {}


def test_merge_dry_run_writes_no_overrides(songs, tmp_path):
    friend, flib, ftracks, main_lib = _friend_with_results(songs, tmp_path)
    tid = ftracks[0]["track_id"]
    _write_overrides(flib, tid, {"instrumental": True})
    m = merge_library(friend.library_root, main_lib, dry_run=True)
    assert m.overrides_copied == 1  # would copy
    assert main_lib.load_overrides(tid) == {}


def _write_reference(lib, track_id, plain):
    path = lib.reference_lyrics_path(track_id)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps({"found": True, "id": 1, "plainLyrics": plain}), encoding="utf-8")
    return path


def test_merge_carries_reference_lyrics_where_missing(songs, tmp_path):
    # Lyrics stamps include the reference (Q7 b), so without it the owner's machine would treat
    # the merged lyrics as stale and redo them from Whisper alone.
    friend, flib, ftracks, main_lib = _friend_with_results(songs, tmp_path)
    a, b = ftracks[0]["track_id"], ftracks[1]["track_id"]
    _write_reference(flib, a, "la la")
    _write_reference(flib, b, "theirs")
    mine = _write_reference(main_lib, b, "mine")
    m = merge_library(friend.library_root, main_lib)
    assert (m.references_copied, m.references_kept_yours) == (1, 1)
    assert main_lib.load_reference_lyrics(a)["plainLyrics"] == "la la"
    assert json.loads(mine.read_text(encoding="utf-8"))["plainLyrics"] == "mine"
    again = merge_library(friend.library_root, main_lib)
    assert (again.references_copied, again.references_same) == (0, 1)


def test_merge_dry_run_writes_no_reference_lyrics(songs, tmp_path):
    friend, flib, ftracks, main_lib = _friend_with_results(songs, tmp_path)
    tid = ftracks[0]["track_id"]
    _write_reference(flib, tid, "la la")
    m = merge_library(friend.library_root, main_lib, dry_run=True)
    assert m.references_copied == 1
    assert main_lib.load_reference_lyrics(tid) is None


def test_merge_rejects_results_for_different_audio(songs, tmp_path):
    handover = tmp_path / "handover"
    export_handover(songs, handover, "mvp")
    (handover / "Night_Drive_Candidates" / "B.mp3").write_bytes(b"different bytes")
    from rdj.config import Paths

    friend = Paths(songs_root=handover, library_root=tmp_path / "friend-library")
    flib, ftracks, flog = _setup(friend)
    run_pass(FakeStems(), ftracks, flib, friend.songs_root, "cpu", flog, echo=_quiet)
    ingest(songs)
    m = merge_library(friend.library_root, Library(songs.library_root))
    assert (m.imported, m.hash_mismatch) == (1, 1)
