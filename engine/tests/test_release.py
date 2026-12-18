"""The release report must not be talked into a pass. Invented votes only."""

import pytest
from tests_support import measured

from rdj import release

GOOD_REEL = {
    "benchmark": "now",
    "planners": {v: dict.fromkeys(release.ENDPOINTS, 0.3) for v in ("rule-2", "rule-3")},
}


def arms(faults=None, missing=False):
    clip = {"sha256": "x", "file": "x.flac"}
    return [
        {"label": "rule-3", "clip": None if missing else clip, "measured": measured(faults)},
        {"label": "rule-2", "clip": clip, "measured": measured()},
    ]


def confirmation(n=40, same=False, songs=None, **kw):
    p = release.protocol("rule-2", "rule-3", ["ann", "bob"], n) | {"declared": "2026-01-01"}
    return {
        "cohort": "confirmation",
        "created": "2026-01-02",
        "protocol": p,
        "duels": [
            {
                "duel_id": f"d{i}",
                "a": songs or f"a{i}",
                "b": f"b{i}",
                "same_sound": same,
                "arms": arms(**kw),
            }
            for i in range(n)
        ],
    }


def votes(data, outcome=None, who=("ann", "bob"), **kw):
    """By default the new planner wins about four of five."""
    out = []
    for i, d in enumerate(data["duels"]):
        for w in who:
            new = "left" if i % 2 else "right"
            old = "right" if new == "left" else "left"
            said = outcome or (old if i % 5 == 0 else new)
            out.append(
                {
                    "vote_id": f"{w}{i}",
                    "time": f"2026-01-03T{i:05d}",
                    "who": w,
                    "duel_id": d["duel_id"],
                    "cohort": "confirmation",
                    "outcome": said,
                    "heard": True,
                    new: {"label": "rule-3"},
                    old: {"label": "rule-2"},
                    **kw,
                }
            )
    return out


def run(data, vs, reel=GOOD_REEL, benchmark="now", approved="the owner"):
    return release.report(data, vs, {}, reel, benchmark, approved)


def test_a_complete_clear_win_would_pass_but_stays_on_hold():
    data = confirmation()
    got = run(data, votes(data))
    assert got["would_pass_as_proposed"], got["checks"]
    assert got["status"] == "hold" and got["open_questions"] == ["Q17", "Q18"]
    assert got["result"]["win_share"] == 0.8
    assert got["result"]["per_listener"]["ann"] == {"answers": 40, "win_share": 0.8}


def lone_win():
    data = confirmation(1)
    return data, votes(data, "right")[:1]


def one_listener_one_song():
    data = confirmation(40, songs="same song")
    return data, votes(data, who=("ann",))


def identical():
    data = confirmation(same=True)
    return data, votes(data, same_sound=True)


def missing_arms():
    data = confirmation(missing=True)
    return data, votes(data)


def unheard():
    data = confirmation()
    return data, votes(data, heard=False)


def only_ties():
    data = confirmation()
    return data, votes(data, "tie")


def only_both_bad():
    data = confirmation()
    return data, votes(data, "both_bad")


def discovery():
    data = confirmation()
    return data, votes(data, cohort="discovery")


def synthetic_listeners():
    data = confirmation()
    return data, votes(data, synthetic=True)


def broken():
    data = confirmation(faults={"silence_s": 1.0})
    return data, votes(data)


def one_answer_short():
    data = confirmation()
    return data, votes(data)[:-1]


def before_the_plan():
    data = confirmation()
    return data, votes(data, time="2025-12-31")


@pytest.mark.parametrize(
    "case",
    [
        lone_win,
        one_listener_one_song,
        identical,
        missing_arms,
        unheard,
        only_ties,
        only_both_bad,
        discovery,
        synthetic_listeners,
        broken,
        one_answer_short,
        before_the_plan,
    ],
    ids=lambda f: f.__name__,
)
def test_weak_evidence_cannot_pass(case):
    got = run(*case())
    assert not got["would_pass_as_proposed"]
    assert got["status"] == "hold"


def test_the_same_songs_over_and_over_are_one_group():
    data = confirmation(40, songs="same song")
    got = run(data, votes(data))
    assert not got["checks"]["enough"]["ok"] and not got["would_pass_as_proposed"]


@pytest.mark.parametrize(
    ("reel", "benchmark"),
    [
        (None, "now"),
        (GOOD_REEL, "newer"),
        (GOOD_REEL, None),
        ({"benchmark": "now", "planners": {"rule-2": GOOD_REEL["planners"]["rule-2"]}}, "now"),
        (
            {
                "benchmark": "now",
                "planners": GOOD_REEL["planners"] | {
                    "rule-3": GOOD_REEL["planners"]["rule-3"] | {"hit10": 0.2}
                },
            },
            "now",
        ),
    ],
)  # fmt: skip
def test_reel_evidence_must_be_current_complete_and_no_worse(reel, benchmark):
    data = confirmation()
    assert not run(data, votes(data), reel, benchmark)["would_pass_as_proposed"]


def test_needs_a_persons_approval_and_a_plan():
    data = confirmation()
    assert not run(data, votes(data), approved=None)["would_pass_as_proposed"]
    del data["protocol"]
    assert not run(data, votes(confirmation()))["would_pass_as_proposed"]
    assert not release.report(None, [], {}, None, None)["would_pass_as_proposed"]


def test_power_grows_with_pairs_and_stays_low_without_a_difference():
    real, none = release.power(0.65), release.power(0.5)
    assert real[240] > real[40] > real[20]
    assert max(none.values()) < 0.06


# --------------------------------------------------------------------------- from rows to endpoints


def _row(who, a, rank=1, exit_bars=0.0, entry_bars=0.0):
    return {
        "planner": who, "a": a, "b": "b", "rank": rank,
        "exit_bars": exit_bars, "entry_bars": entry_bars,
    }  # fmt: skip


def test_joint_comes_from_one_plan_and_no_plan_is_a_miss():
    rows = [
        _row("rule-2", "x"),
        _row("rule-2", "y", 11, 0.0, 5.0),
        _row("rule-4", "x", 3, 5.0, 0.0),
        _row("rule-4", "y", None, None, None),
    ]
    got = release.reel_report(rows, "digest")
    assert got["benchmark"] == "digest"
    assert got["planners"]["rule-2"] == {
        "pairs": 2,
        "hit10": 0.5,
        "exit": 1.0,
        "entry": 0.5,
        "joint": 0.5,
    }
    assert got["planners"]["rule-4"] == {
        "pairs": 2,
        "hit10": 0.5,
        "exit": 0.0,
        "entry": 0.5,
        "joint": 0.0,
    }


def test_planners_must_have_met_the_same_transitions():
    with pytest.raises(ValueError, match="same transitions"):
        release.reel_report([_row("rule-2", "x"), _row("rule-4", "y")], "digest")
