"""Runner resumability, staleness, failure isolation, and handover/merge, with a fake analyzer."""

from __future__ import annotations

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
