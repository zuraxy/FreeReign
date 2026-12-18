"""What the arena page shows about songs, sound and finished duels."""

import io

import numpy as np
import pytest
import soundfile as sf
from mutagen.id3 import APIC, ID3

from rdj import cards


def test_a_wave_follows_the_sound(tmp_path):
    quiet, loud = 0.1 * np.ones(8000), 0.8 * np.ones(8000)
    path = tmp_path / "x.flac"
    sf.write(path, np.stack([np.r_[quiet, loud]] * 2, axis=1), 8000)
    got = cards.wave(path, 10)
    assert len(got) == 10 and got[-1] == 100
    assert got[0] == pytest.approx(12, abs=1) and got[0] == got[4] < got[5]
    assert cards.wave(tmp_path / "gone.flac") == []
    (tmp_path / "bad.flac").write_bytes(b"not a clip")
    assert cards.wave(tmp_path / "bad.flac") == []


def test_a_cover_is_the_picture_in_the_file(tmp_path):
    path = tmp_path / "song.mp3"
    tags = ID3()
    tags.add(APIC(encoding=3, mime="image/jpeg", type=3, desc="", data=b"\xff\xd8pic"))
    buf = io.BytesIO()
    tags.save(buf)
    path.write_bytes(buf.getvalue())
    record = {"primary_source": {"path": "song.mp3"}}
    assert cards.cover(tmp_path, record) == (b"\xff\xd8pic", "image/jpeg")
    assert cards.cover(tmp_path, {"primary_source": {"path": "gone.mp3"}}) is None
    assert cards.cover(tmp_path, {}) is None


def test_only_pictures_are_served_as_covers(tmp_path):
    tags = ID3()
    tags.add(APIC(encoding=3, mime="text/html", type=3, desc="", data=b"<script>"))
    buf = io.BytesIO()
    tags.save(buf)
    (tmp_path / "song.mp3").write_bytes(buf.getvalue())
    assert cards.cover(tmp_path, {"primary_source": {"path": "song.mp3"}}) is None


def test_both_kinds_of_plans_are_described_the_same_way():
    new = {
        "move": "bridge",
        "beat_a_s": 0.5,
        "launch_beat": -16.0,
        "stop_beat": 8.0,
        "reveal_a": {"time_s": 100.18},
        "reveal_b": {"time_s": 46.2},
        "actions": [{"start_beat": -16.0, "end_beat": -8.0}],
    }
    want = {"technique": "Gradual blend", "bars": 6.0, "seconds": 12.0}
    assert cards.technique(new) == want | {"leaves_s": 100.18, "enters_s": 46.2}
    old = {
        "move": "echo_out",
        "features": {"bpm_a": 120.0},
        "exit": {"time_s": 90.0},
        "entry": {"time_s": 60.0},
        "primitives": [
            {"start_beat": -2.0, "end_beat": 6.0},
            {"start_beat": 0.0, "end_beat": None},
        ],
    }
    want = {"technique": "Echo out", "bars": 2.0, "seconds": 4.0}
    assert cards.technique(old) == want | {"leaves_s": 90.0, "enters_s": 60.0}


def test_an_unknown_move_still_has_a_name():
    got = cards.technique({"move": "new_thing"})
    assert got["technique"] == "New thing" and got["bars"] is None
