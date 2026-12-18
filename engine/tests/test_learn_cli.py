"""`rdj learn` end to end on an invented experiment root: exit codes, reports and refusals."""

import json

import pytest
from test_duels import answer, duel, save
from tests_support import measured, world

from rdj import duels, preference
from rdj.cli import main


@pytest.fixture
def lab(tmp_path):
    (tmp_path / "library").mkdir()
    return tmp_path


def run(lab, *args):
    return main(["learn", *args, "--lab", str(lab)])


def reports(lab, kind):
    return [json.loads(p.read_text()) for p in (lab / "runs" / kind).glob("*/report.json")]


@pytest.mark.parametrize(
    ("source", "target"),
    [("review", "acceptance"), ("arena", "preference"), ("review", "favorites")],
)
def test_no_answers_gives_a_precise_report_and_no_model(lab, capsys, source, target):
    assert run(lab, "fit", "--source", source, "--target", target, "--shadow") == 3
    (got,) = reports(lab, "learn-fit")
    assert got["status"] == "insufficient_data" and got["missing"] and got["ask_next"]
    assert not (lab / "models").exists()
    assert "insufficient_data" in capsys.readouterr().out


def test_models_need_the_shadow_flag_and_hearts_are_not_votes(lab):
    with pytest.raises(SystemExit, match="shadow"):
        run(lab, "fit", "--source", "arena", "--target", "preference")
    with pytest.raises(SystemExit, match="favorites"):
        run(lab, "fit", "--source", "review", "--target", "preference", "--shadow")


def test_enough_duels_make_a_shadow_model_that_evaluation_uses(lab, capsys):
    clipped = [measured({"a_line_clipped_s": 1.2}), measured({"beat_hole": 1.0})]
    ds = [duel(n) for n in range(60)]
    for n, d in enumerate(ds):
        d["arms"][1]["measured"] = clipped[n % 2]
    save(lab, ds)
    for n, d in enumerate(ds):  # an invented listener who minds cut lines only
        worse = duels.shown(lab, "ann", d)
        clean = "left" if worse["left"] == 0 else "right"
        answer(lab, "ann", d["duel_id"], clean if n % 2 == 0 else ("left", "right")[n % 4 // 2])
    assert run(lab, "fit", "--source", "arena", "--target", "preference", "--shadow") == 0
    (got,) = reports(lab, "learn-fit")
    assert got["counts"]["rows"] == 60 and got["weights"]["cut_lines"] < 0
    model = preference.newest(lab / "models", "preference")
    assert model["model_id"] == got["model_id"]
    assert run(lab, "evaluate", "--cohort", "discovery", "--shadow") == 0
    (ev,) = reports(lab, "learn-evaluate")
    assert ev["models"]["preference"] == model["model_id"]
    assert ev["targets"]["preference"]["fresh"] is None  # it has seen all of these
    assert "rule-2 stays in control" in capsys.readouterr().out


def test_fresh_answers_are_scored_without_fitting_again(lab):
    data = world(n=320)
    _, model = preference.train(data)
    assert preference.on_fresh(model, data) is None
    rows = [r.__class__(**{**r.__dict__, "id": f"new-{r.id}"}) for r in world(n=200, seed=9).rows]
    got = preference.on_fresh(model, data.__class__("preference", rows, {}, 200))
    assert got["rows"] == 200 and got["model"]["log_loss"] < got["coin"]["log_loss"]


def test_the_sealed_set_needs_an_opt_in_and_the_report_holds(lab, capsys):
    with pytest.raises(SystemExit, match="opt-in"):
        run(lab, "release", "build", "--panel", "ann,bob", "--pairs", "2", "--seed", "1")
    assert run(lab, "release", "report") == 3
    assert "status: hold" in capsys.readouterr().out


# --------------------------------------------------------------------------- the v4 study


def test_the_v4_study_waits_for_answers_before_it_goes_on(lab, tmp_path, capsys):
    study = tmp_path / "study"
    with pytest.raises(SystemExit, match="answers"):
        run(lab, "v4", "build", "--study", str(study), "--name", "v4-r02", "--round", "2",
            "--seed", "1")  # fmt: skip
    ds = [duel(n, half="prep", changed_ms=[5000, 15000]) for n in range(2)]
    data = {"set": "v4-r01", "cohort": "discovery", "created": "2026-01-01T00:00:00Z"}
    duels.save_set(lab, data | {"study": "v4", "round": 1, "duels": ds})
    assert run(lab, "v4", "analyze", "--study", str(study), "--name", "v4-r01") == 3
    assert "wait" in capsys.readouterr().out
    assert len(list((study / "reports").glob("*/analysis.json"))) == 1


def test_listeners_word_that_they_heard_is_recorded_and_used(lab, tmp_path):
    study = tmp_path / "study"
    ds = [duel(n, half="prep", changed_ms=[5000, 15000]) for n in range(2)]
    data = {"set": "v4-r01", "cohort": "discovery", "created": "2026-01-01T00:00:00Z"}
    duels.save_set(lab, data | {"study": "v4", "round": 1, "duels": ds})
    said = ("v4", "heard", "--study", str(study), "--name", "v4-r01", "--listener", "ann",
            "--said", "we listened to both clips in full", "--by", "ann")  # fmt: skip
    assert run(lab, *said) == 0
    run(lab, "v4", "analyze", "--study", str(study), "--name", "v4-r01")
    got = json.loads(next((study / "reports").glob("*/analysis.json")).read_text())
    assert got["on_their_word"] == ["ann"]
    run(lab, "v4", "report", "--study", str(study), "--name", "v4-r01")
    (report,) = (study / "reports").glob("*/report.md")
    assert "on their word that they heard every pair in full: ann" in report.read_text()


def test_a_set_that_someone_has_cannot_be_drawn_again(lab, tmp_path):
    ds = [duel(0, half="prep", changed_ms=[5000, 15000])]
    data = {"set": "v4-r01", "cohort": "discovery", "created": "2026-01-01T00:00:00Z"}
    duels.save_set(lab, data | {"study": "v4", "round": 1, "duels": ds})
    amend = ("v4", "amend", "--study", str(tmp_path / "s"), "--name", "v4-r01", "--seed", "2")
    sent = lab / "learn" / "packs" / "x.json"
    sent.parent.mkdir(parents=True, exist_ok=True)
    sent.write_text(json.dumps({"set": "v4-r01"}))
    with pytest.raises(SystemExit, match="pack"):
        run(lab, *amend)
    answer(lab, "ann", "duel-0")
    with pytest.raises(SystemExit, match="answers"):
        run(lab, *amend)


def test_only_study_sets_can_be_analyzed_as_rounds(lab, tmp_path):
    save(lab, [duel(0)])
    with pytest.raises(SystemExit, match="v4 study"):
        run(lab, "v4", "verify", "--study", str(tmp_path / "s"), "--name", "batch")


def test_preflight_counts_what_is_left_and_freezes_the_families(lab, tmp_path, capsys):
    study = tmp_path / "study"
    assert run(lab, "v4", "preflight", "--study", str(study)) == 0
    audit = json.loads((study / "m0" / "audit.json").read_text())
    assert set(audit["capacity"]) == {"development", "validation", "confirmation"}
    assert len(list((lab / "learn" / "families").glob("*.json"))) == 1


def test_the_blind_index_names_both_next_songs_in_an_order_that_says_nothing(lab, tmp_path):
    study = tmp_path / "study"
    d = duel(5, half="select", changed_ms=[0, 30000])
    d["arms"] = [d["arms"][0] | {"b": "zz5"}, d["arms"][1] | {"b": "aa5"}]
    data = {"set": "v4-r02", "cohort": "discovery", "created": "2026-01-01T00:00:00Z"}
    duels.save_set(lab, data | {"study": "v4", "round": 2, "duels": [d]})
    assert run(lab, "v4", "index", "--study", str(study), "--name", "v4-r02") == 0
    text = (study / "blind" / "index.md").read_text(encoding="utf-8")
    assert "a5 → aa5 or zz5" in text


def test_the_blind_index_and_the_report_give_no_version_away(lab, tmp_path):
    study = tmp_path / "study"
    ds = [duel(n, half="prep", changed_ms=[5000, 15000]) for n in range(2)]
    data = {"set": "v4-r01", "cohort": "discovery", "created": "2026-01-01T00:00:00Z"}
    duels.save_set(lab, data | {"study": "v4", "round": 1, "duels": ds})
    track = lab / "library" / ds[0]["a"] / "track.json"
    track.parent.mkdir(parents=True)
    rec = {"track_id": ds[0]["a"], "artists": "Khalid, Normani", "title": "Love Lies"}
    track.write_text(json.dumps(rec), encoding="utf-8")
    assert run(lab, "v4", "index", "--study", str(study), "--name", "v4-r01") == 0
    text = (study / "blind" / "index.md").read_text(encoding="utf-8")
    text += (study / "blind" / "manifest.json").read_text(encoding="utf-8")
    assert "duel-0" in text and "duel-1" in text
    assert "Khalid, Normani - Love Lies" in text
    assert not any(s in text for s in ("plan-", "prep", "rule-", "stratum", 'label"'))
    assert run(lab, "v4", "report", "--study", str(study), "--name", "v4-r01") == 3
    (report,) = (study / "reports").glob("*/report.md")
    assert "nobody has answered" in report.read_text(encoding="utf-8")
