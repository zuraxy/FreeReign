"""Rule planner (ENG-005) and the MVP route rules (ENG-025). Track data is built in memory: no
audio, no library."""

from __future__ import annotations

import json

import pytest

from rdj import planner
from rdj.labels import TrackLabels
from rdj.plan import Plan
from rdj.store import Library, Stamp


@pytest.fixture(autouse=True)
def _rule1(monkeypatch):
    """These tests pin down `rule-1`, the baseline; `rule-2` has its own (test_rule2.py)."""
    monkeypatch.setattr(planner, "PLANNER_VERSION", planner.RULE_1)


INTL = TrackLabels("international", "default", False, "default")
OPM = TrackLabels("opm", "playlist", False, "default")
MIXED = TrackLabels("international", "default", True, "survey")


def view(tid="A", bpm=120.0, n_bars=64, camelot="8A", conf=0.2, labels=INTL, **kw):
    bar = 4 * 60.0 / bpm
    first = kw.pop("first", 0.5)
    downbeats = [round(first + i * bar, 3) for i in range(n_bars)]
    vocals = kw.pop("vocals", [-20.0] * n_bars)
    return planner.TrackView(
        track_id=tid,
        label=f"Artist - {tid}",
        bpm=bpm,
        downbeats=downbeats,
        camelot=camelot,
        key_confidence=conf,
        lufs=kw.pop("lufs", -8.0),
        rms_db=kw.pop("rms", [-12.0] * n_bars),
        vocals_db=vocals,
        instrumental_db=[-14.0] * n_bars,
        sections=kw.pop("sections", [0, 16, 32, 48]),
        phrase_starts=kw.pop("phrases", list(range(0, n_bars, 8))),
        labels=labels,
        stamps={"beats": {"analyzer": "beats", "version": "1"}},
    )


# --------------------------------------------------------------------------- pure parts


@pytest.mark.parametrize(
    ("a", "b", "d"),
    [
        ("8A", "8A", 0),
        ("8A", "9A", 1),
        ("12A", "1A", 1),
        ("8A", "8B", 1),
        ("8A", "10A", 2),
        ("8A", "9B", 2),
        ("1A", "7A", 6),
        ("1A", "7B", 7),
    ],
)
def test_camelot_distance(a, b, d):
    assert planner.camelot_distance(a, b) == d


def test_tempo_gap_folds_half_and_double_time():
    assert planner.tempo_gap(120, 120) == (0.0, 1.0)
    assert planner.tempo_gap(81, 160) == (pytest.approx(-1.23, abs=0.01), 2.0)
    assert planner.tempo_gap(128, 64) == (0.0, 0.5)
    gap, fold = planner.tempo_gap(100, 110)
    assert (round(gap, 1), fold) == (10.0, 1.0)


def test_route_rules():
    assert planner.block_reason(INTL, INTL) is None
    assert "OPM" in planner.block_reason(OPM, INTL)
    assert "OPM" in planner.block_reason(INTL, OPM)
    assert planner.block_reason(OPM, OPM) is None
    assert planner.allowed_moves(INTL, INTL) >= {"cut", "echo_out"}
    for lab in ((MIXED, INTL), (INTL, MIXED)):
        moves = planner.allowed_moves(*lab)
        assert "cut" in moves and not moves & planner.WORDPLAY_MOVES


def test_exits_and_entries_sit_on_phrases_and_sections_in_range():
    a, b = view("A"), view("B")
    exits = planner.exit_points(a)
    entries = planner.entry_points(b)
    assert {p.bar for p in exits} == {16, 24, 32, 40, 48, 56}  # 25%..end-4 bars
    assert {p.bar for p in entries} == {0, 8, 16, 24, 32}  # first 60%, room to play
    by_bar = {p.bar: p for p in exits}
    assert by_bar[32].kind == "section" and by_bar[24].kind == "phrase"
    assert by_bar[32].time_s == a.downbeats[32]


# --------------------------------------------------------------------------- plans


def test_plans_are_sorted_deterministic_and_well_formed():
    a, b = view("A"), view("B", bpm=124.0, camelot="9A")
    plans = planner.plan_pair(a, b)
    again = planner.plan_pair(a, b)
    assert [p.plan_id for p in plans] == [p.plan_id for p in again]
    assert len({p.plan_id for p in plans}) == len(plans)
    assert [p.score for p in plans] == sorted((p.score for p in plans), reverse=True)
    assert {p.move for p in plans} == {"cut", "echo_out"}
    best = plans[0]
    assert best.planner_version == planner.PLANNER_VERSION
    assert set(best.components) == set(planner.WEIGHTS[best.move])
    assert all(0.0 <= v <= 1.0 for v in best.components.values())
    assert best.features["camelot_distance"] == 1
    d = best.to_dict()
    json.dumps(d)  # serializable
    assert d["plan_id"] == best.plan_id and d["schema"] == 1
    assert d["inputs"]["a"]["beats"]["analyzer"] == "beats"


def test_plan_id_changes_with_content():
    a, b = view("A"), view("B")
    p = planner.plan_pair(a, b)[0]
    other = Plan(**{**p.__dict__, "move": "echo_out" if p.move == "cut" else "cut"})
    assert other.plan_id != p.plan_id


def test_blocked_pair_has_no_plans():
    with pytest.raises(planner.RouteBlocked, match="OPM"):
        planner.plan_pair(view("A", labels=OPM), view("B"))


def test_key_clash_and_tempo_gap_lower_the_score():
    a = view("A")
    close = planner.plan_pair(a, view("B", camelot="8A"))[0].score
    clash = planner.plan_pair(a, view("B", camelot="2B"))[0].score
    far = planner.plan_pair(a, view("B", bpm=150.0))[0].score
    assert close > clash and close > far


def test_low_key_confidence_softens_a_clash():
    a = view("A")
    sure = planner.plan_pair(a, view("B", camelot="2B", conf=0.3))[0].components["key"]
    unsure = planner.plan_pair(a, view("B", camelot="2B", conf=0.005))[0].components["key"]
    assert unsure > sure


def test_cutting_through_a_vocal_line_is_penalized():
    vocals = [-60.0] * 64
    vocals[39] = vocals[40] = -15.0  # A sings across bar 40
    a = view("A", vocals=vocals)
    plans = {(p.move, p.exit.bar, p.entry.bar): p for p in planner.plan_pair(a, view("B"))}
    through = plans[("cut", 40, 0)]
    clean = plans[("cut", 48, 0)]
    assert through.features["a_vocal_through"] and not clean.features["a_vocal_through"]
    assert through.components["vocals"] < clean.components["vocals"]
    assert "vocal line" in through.why


def test_energy_direction():
    a = view("A", rms=[-14.0] * 64)
    louder = view("B", rms=[-8.0] * 64)
    up = planner.plan_pair(a, louder, direction="up")[0].components["energy"]
    down = planner.plan_pair(a, louder, direction="down")[0].components["energy"]
    assert up > down


def test_why_names_the_move_points_keys_and_tempo():
    p = planner.plan_pair(view("A"), view("B", bpm=124.0, camelot="9A"))[0]
    for part in (f"A bar {p.exit.bar}", f"B bar {p.entry.bar}", "8A → 9A", "120 → 124 BPM"):
        assert part in p.why


def test_primitives_follow_the_move():
    plans = planner.plan_pair(view("A"), view("B"))
    cut = next(p for p in plans if p.move == "cut")
    echo = next(p for p in plans if p.move == "echo_out")
    kinds = lambda p: {(x.deck, x.kind) for x in p.primitives}  # noqa: E731
    assert kinds(cut) == {("A", "stop"), ("B", "start")}
    assert {("A", "echo"), ("A", "stop"), ("B", "start")} <= kinds(echo)
    start = next(x for x in cut.primitives if x.kind == "start")
    assert start.params["from_s"] == cut.entry.time_s


def test_next_tracks_ranks_by_best_plan_and_skips_blocked():
    a = view("A")
    pool = [
        a,
        view("close", camelot="8A"),
        view("clash", camelot="2B"),
        view("opm", camelot="8A", labels=OPM),
    ]
    ranked = planner.next_tracks(a, pool, k=5)
    assert [p.b for p in ranked] == ["close", "clash"]


# --------------------------------------------------------------------------- loading


def _store(lib: Library, tid: str, *, overrides=None) -> None:
    lib.save_track(
        {
            "track_id": tid,
            "title": tid,
            "artists": "X",
            "available": True,
            "primary_source": {"sha256": "s"},
        }
    )
    n = 32
    downbeats = [i * 2.0 for i in range(n)]
    data = {
        "beats": {"bpm": 120.0, "downbeats": downbeats},
        "key": {"camelot": "8A", "confidence": 0.1},
        "energy": {
            "lufs": -9.0,
            "rms_db": [-12.0] * n,
            "vocals_db": [-20.0] * n,
            "instrumental_db": [-14.0] * n,
        },
        "structure": {
            "sections": [{"start_bar": 0}, {"start_bar": 16}],
            "phrase_starts": [0, 8, 16, 24],
        },
    }
    for name, res in data.items():
        lib.save_analysis(tid, name, Stamp(name, "1", "m", "s"), res)
    if overrides:
        (lib.track_dir(tid) / "overrides.json").write_text(json.dumps(overrides), encoding="utf-8")


def test_load_view_reads_results_and_overrides_win(tmp_path):
    lib = Library(tmp_path)
    _store(lib, "T", overrides={"bpm": 61.0, "key": "9B"})
    v = planner.load_view(lib, "T", {"T": INTL})
    assert (v.bpm, v.camelot, v.key_confidence) == (61.0, "9B", 1.0)
    assert v.sections == [0, 16] and v.phrase_starts == [0, 8, 16, 24]
    assert v.stamps["key"]["analyzer"] == "key"


def test_load_view_says_what_is_missing(tmp_path):
    lib = Library(tmp_path)
    _store(lib, "T")
    (lib.analysis_json("T", "structure")).unlink()
    with pytest.raises(planner.MissingAnalysis, match="structure"):
        planner.load_view(lib, "T", {"T": INTL})


# --------------------------------------------------------------------------- CLI


def _cli(tmp_path, *argv):
    from rdj.cli import main

    return main(["--songs-root", str(tmp_path / "songs"), "--library-root", str(tmp_path), *argv])


def test_cli_plan_pair_ranks_next_songs_and_reports_labels(tmp_path, capsys):
    lib = Library(tmp_path)
    for tid in ("A1", "B2", "C3"):
        _store(lib, tid)
    assert _cli(tmp_path, "plan", "A1", "B2", "--top", "2") == 0
    out = capsys.readouterr().out
    assert out.count(" bar ") >= 2 and "A: X - A1" in out
    assert _cli(tmp_path, "plan", "A1", "--selection", "all", "--json") == 0
    plans = json.loads(capsys.readouterr().out)
    assert {p["b"] for p in plans} == {"B2", "C3"}
    assert _cli(tmp_path, "labels", "--selection", "all") == 0
    assert "3 tracks" in capsys.readouterr().out


def test_cli_plan_refuses_a_blocked_pair(tmp_path, capsys):
    lib = Library(tmp_path)
    _store(lib, "A1", overrides={"scene": "opm"})
    _store(lib, "B2")
    assert _cli(tmp_path, "plan", "A1", "B2") == 1
    assert "OPM" in capsys.readouterr().err


def test_cli_plan_asks_when_a_name_is_ambiguous(tmp_path):
    lib = Library(tmp_path)
    _store(lib, "A1")
    _store(lib, "A2")
    with pytest.raises(SystemExit, match="matches 2 tracks"):
        _cli(tmp_path, "plan", "X - A")
