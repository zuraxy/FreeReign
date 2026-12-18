"""The listening room's API (WEB-12): local, blind, and nothing lost."""

from __future__ import annotations

import json
import time

import pytest

pytest.importorskip("fastapi")

from fastapi import FastAPI  # noqa: E402
from fastapi.testclient import TestClient  # noqa: E402
from test_reviewdb import a_set  # noqa: E402

from rdj import review_api, reviewset  # noqa: E402

WEB = "http://127.0.0.1:3000"


def make(root, render=None, n=2):
    if not reviewset.list_sets(root):
        data = a_set(n)
        path = reviewset.set_path(root, "t")
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(json.dumps(data), encoding="utf-8")
        clips = reviewset.clips_dir(root)
        clips.mkdir(parents=True)
        for c in data["comparisons"]:
            for a in c["arms"]:
                (clips / a["clip"]["file"]).write_bytes(bytes(range(200)) * 5)
    app = FastAPI()
    review_api.mount(app, root, origins=(WEB,), known=lambda t: t in "xyz", render=render)
    return TestClient(app, base_url="http://127.0.0.1:8765", headers={"Origin": WEB})


@pytest.fixture
def client(tmp_path):
    return make(tmp_path)


def start(client, cid="cmp000", who="ann"):
    return client.post("/api/review/sessions", json={"comparison_id": cid, "reviewer": who})


def test_a_review_from_list_to_reveal(client):
    rows = client.get("/api/review/pairs", params={"reviewer": "ann"}).json()["comparisons"]
    assert [r["status"] for r in rows] == ["new", "new"]
    assert rows[0]["tracks"] == {"a": "a0", "b": "b0"}
    s = start(client).json()
    url = f"/api/review/sessions/{s['session_id']}"
    arm = s["arms"][0]["arm"]
    e = {"event_id": "evt-0001", "type": "marks_changed", "expected_revision": 0}
    e |= {"arm": arm, "marks": {"bad": True, "best": True}}
    got = client.post(f"{url}/events", json=e)
    assert got.status_code == 200 and got.json()["revision"] == 1
    assert client.post(f"{url}/events", json=e).json()["repeated"]
    stale = client.post(f"{url}/events", json=e | {"event_id": "evt-0002"})
    assert stale.status_code == 409
    assert stale.json()["current"]["state"]["arms"][arm]["marks"]["best"]
    assert "reload" in stale.json()["detail"]
    e = {"event_id": "evt-0003", "type": "submit", "expected_revision": 1}
    assert client.post(f"{url}/events", json=e).status_code == 200
    e = {"event_id": "evt-0004", "type": "reveal", "expected_revision": 2}
    shown = client.post(f"{url}/events", json=e).json()
    assert {a["reveal"]["label"] for a in shown["arms"]} == {"rule-1", "rule-2", "rule-3"}


def test_a_restarted_server_has_everything(client, tmp_path):
    s = start(client).json()
    again = make(tmp_path)
    assert again.get(f"/api/review/sessions/{s['session_id']}").json() == s


def test_media_is_played_by_token_with_ranges(client):
    s = start(client).json()
    got = client.get(s["arms"][0]["media_url"], headers={"Range": "bytes=10-19"})
    assert got.status_code == 206 and len(got.content) == 10
    assert got.headers["content-type"] == "audio/flac"
    everything = json.dumps(dict(got.headers)) + json.dumps(s)
    for secret in ("rule-", ".flac", "cmp000.", "hint"):
        assert secret not in everything.replace("audio/flac", "")
    for bad in ("nope", "..%2F..%2Freview.sqlite3", "000" * 8 + ".flac"):
        assert client.get(f"/api/review/media/{bad}").status_code == 404


def test_only_the_local_app_may_write_and_only_locally(client):
    body = {"comparison_id": "cmp000", "reviewer": "ann"}
    for origin in ("http://evil.example", "http://127.0.0.1:9999", "null"):
        r = client.post("/api/review/sessions", json=body, headers={"Origin": origin})
        assert r.status_code == 403
    del client.headers["Origin"]
    assert client.post("/api/review/sessions", json=body).status_code == 403
    r = client.get("/api/review/pairs", headers={"Host": "rebind.example:8765"})
    assert r.status_code == 403


def test_errors_are_plain(client):
    assert start(client, "nope").status_code == 404
    assert start(client, who="Not OK").status_code == 422
    assert client.get("/api/review/sessions/nope").status_code == 404
    s = start(client).json()
    r = client.post(f"/api/review/sessions/{s['session_id']}/events", json={"type": "erase"})
    assert r.status_code == 422 and "event_id" in r.json()["detail"]


def test_test_listeners_never_count(client):
    s = start(client, who="test-robot").json()
    e = {"event_id": "evt-0001", "type": "submit", "expected_revision": 0}
    client.post(f"/api/review/sessions/{s['session_id']}/events", json=e)
    got = client.get("/api/review/results").json()
    assert got["reviews"] == 1 and got["eligible"] == 0 and got["excluded"]["synthetic"] == 1


def test_export_writes_a_new_folder_each_time(client, tmp_path):
    start(client)
    one = client.post("/api/review/export", json={}).json()
    two = client.post("/api/review/export", json={"include_notes": True}).json()
    assert one["name"] != two["name"] and one["reviews"] == 1
    assert (tmp_path / "exports" / one["name"] / "reviews.jsonl").is_file()
    z = client.get(f"/api/review/export/{one['name']}")
    assert z.status_code == 200 and z.content[:2] == b"PK"
    assert client.get("/api/review/export/..").status_code == 404


# --------------------------------------------------------------------------- jobs


def wait(client, job, status):
    for _ in range(100):
        got = client.get(f"/api/review/jobs/{job['job_id']}").json()
        if got["status"] in status:
            return got
        time.sleep(0.05)
    raise AssertionError(got)


def test_a_new_pair_is_rendered_once_and_can_be_reviewed(tmp_path):
    made = []

    def render(a, b, step):
        step("planning")
        made.append((a, b))
        c = a_set(3)["comparisons"][2]
        return c | {"a": a, "b": b}

    client = make(tmp_path, render)
    job = client.post("/api/review/jobs", json={"a": "x", "b": "y"}).json()
    got = wait(client, job, {"completed"})
    assert got["comparison_id"] == "cmp002" and made == [("x", "y")]
    assert start(client, "cmp002").status_code == 200
    ids = [c["comparison_id"] for c in reviewset.load_set(tmp_path, "my-pairs")["comparisons"]]
    assert ids == ["cmp002"]


def test_a_failed_render_says_so_and_the_next_still_runs(tmp_path):
    def render(a, b, step):
        if a == "x":
            raise RuntimeError("secret /home/path broke")
        if a == "y":
            raise review_api.CantRender("these two songs can't follow each other")
        return a_set(3)["comparisons"][2]

    client = make(tmp_path, render)
    jobs = [
        client.post("/api/review/jobs", json={"a": a, "b": b}).json()
        for a, b in (("x", "y"), ("y", "z"), ("z", "x"))
    ]
    first = wait(client, jobs[0], {"failed"})
    assert "/home" not in first["reason"]
    second = wait(client, jobs[1], {"unavailable"})
    assert "can't follow" in second["reason"]
    assert wait(client, jobs[2], {"completed"})


def test_jobs_are_checked(client):
    assert client.post("/api/review/jobs", json={"a": "x", "b": "x"}).status_code == 422
    assert client.post("/api/review/jobs", json={"a": "x", "b": "song"}).status_code == 404
    assert client.post("/api/review/jobs", json={"a": "x", "b": "y"}).status_code == 409


def test_a_blind_duel_from_first_look_to_the_next(client, tmp_path):
    from test_duels import duel, save

    save(tmp_path, [duel(0), duel(1)])
    (reviewset.clips_dir(tmp_path) / "x0-sha.flac").write_bytes(b"x" * 50)
    (reviewset.clips_dir(tmp_path) / "y0-sha.flac").write_bytes(b"y" * 50)
    (reviewset.clips_dir(tmp_path) / "x1-sha.flac").write_bytes(b"x" * 50)
    (reviewset.clips_dir(tmp_path) / "y1-sha.flac").write_bytes(b"y" * 50)
    got = client.post("/api/review/duels/next", json={"reviewer": "ann"}).json()
    assert (got["total"], got["answered"]) == (2, 0)
    sides = {client.get(got["duel"]["media"][s]).content[:1] for s in ("left", "right")}
    assert sides == {b"x", b"y"}
    assert client.get("/api/review/duel-media/" + "0" * 64).status_code == 404
    vote = {"vote_id": "vote-00001", "reviewer": "ann", "duel_id": got["duel"]["duel_id"]}
    vote |= {"outcome": "tie", "played": {s: [[0, 30000]] for s in ("left", "right")}}
    after = client.post("/api/review/duels/votes", json=vote)
    assert after.status_code == 200 and after.json()["answered"] == 1
    assert "plan" not in after.text
    assert client.post("/api/review/duels/votes", json=vote).json() == after.json()
    twice = client.post("/api/review/duels/votes", json=vote | {"vote_id": "vote-00002"})
    assert twice.status_code == 422
    foreign = client.post("/api/review/duels/votes", json=vote, headers={"Origin": "http://x.y"})
    assert foreign.status_code == 403
    note = {"reviewer": "ann", "duel_id": vote["duel_id"], "notes": {"both": "wrong songs"}}
    assert client.post("/api/review/duels/notes", json=note).json() == {"saved": True}
    assert client.post("/api/review/duels/notes", json=note | {"notes": 1}).status_code == 422


def test_the_arena_gets_songs_covers_and_a_result(tmp_path):
    from test_duels import duel, save

    save(tmp_path, [duel(0, a="x", b="y"), duel(1, a="y", b="z")])
    app = FastAPI()
    review_api.mount(
        app,
        tmp_path,
        origins=(WEB,),
        known=lambda t: t in "xyz",
        about=lambda t: {"title": f"Title {t}", "artist": "Ann", "bpm": 120.0},
        cover=lambda t: (b"pic", "image/png") if t == "x" else None,
    )
    c = TestClient(app, base_url="http://127.0.0.1:8765", headers={"Origin": WEB})
    got = c.post("/api/review/duels/next", json={"reviewer": "ann"}).json()
    song = got["duel"]["songs"]["a"]
    assert song["title"].startswith("Title ") and got["result"] is None
    assert c.get("/api/review/covers/x").headers["content-type"] == "image/png"
    assert c.get("/api/review/covers/y").status_code == 404
    assert c.get("/api/review/covers/nope").status_code == 404
    vote = {"vote_id": "vote-00001", "reviewer": "ann", "duel_id": got["duel"]["duel_id"]}
    vote |= {"outcome": "left", "played": {"left": [[0, 30000]], "right": [[0, 30000]]}}
    after = c.post("/api/review/duels/votes", json=vote).json()
    assert after["result"]["duel_id"] == vote["duel_id"] and after["today"] == 1
    assert after["duel"]["duel_id"] != vote["duel_id"]


def test_duel_listeners_need_a_proper_name(client):
    for who in ("", None, "../x", 7):
        r = client.post("/api/review/duels/next", json={"reviewer": who})
        assert r.status_code == 422
