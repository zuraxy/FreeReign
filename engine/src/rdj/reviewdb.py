"""The listening room's record (ENG-043): who heard what, in which order, and what they said.

SQLite in the experiment root, on this machine only. Everything a listener does is an event that
is stored once, in order, and never changed; the state shown in the browser is computed from the
events. So a refresh, a restart or a lost reply can't lose or double anything:

- an event has an ID from the browser. The same event again gets the same answer; another event
  under that ID is a conflict;
- an edit (marks, reasons, notes, pair fit, submit, skip, reveal) names the revision it was made
  on. If another tab edited first, it is refused and the current state comes back;
- playback, position and bookmarks only add up, so they need no revision.

What each version is stays on the server until the listener has submitted and asks. The first
submission is kept as it was; edits after the reveal are marked as made unblinded.

These are exploratory three-way reviews. They are never arena votes (D13).
"""

from __future__ import annotations

import itertools
import json
import random
import re
import secrets
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path
from typing import Any

from rdj import lab

DB_NAME = "review.sqlite3"
REVIEWER = re.compile(r"^[a-z0-9][a-z0-9_-]{0,23}$")
EVENT_ID = re.compile(r"^[A-Za-z0-9_-]{6,64}$")
MARKS = ("bad", "good", "best")
REASONS = (
    "double_beat",
    "missing_beat",
    "vocal_crowding",
    "clipped_pickup",
    "bass",
    "harmony",
    "style",
    "length",
    "processing",
    "payoff",
)
FITS = ("yes", "unsure", "no")
NAMES = ("A", "B", "C")
HEARD_SHARE = 0.9  # of the required span, in stretches really played
NOTE_MAX = 2000
EDITS = {"marks_changed", "reasons_changed", "note_changed", "pair_fit_changed"}
STEPS = {"submit", "skip", "reveal"}
ADDS = {"play_interval", "position_changed", "bookmark_added", "bookmark_removed"}

MIGRATIONS = [
    """
    CREATE TABLE runs (
        run_id TEXT PRIMARY KEY, set_name TEXT NOT NULL, cohort TEXT NOT NULL,
        source TEXT NOT NULL, created TEXT NOT NULL
    );
    CREATE TABLE pairs (
        pair_id TEXT PRIMARY KEY, a TEXT NOT NULL, b TEXT NOT NULL,
        a_label TEXT NOT NULL, b_label TEXT NOT NULL
    );
    CREATE TABLE comparisons (
        comparison_id TEXT PRIMARY KEY, run_id TEXT NOT NULL REFERENCES runs,
        pair_id TEXT NOT NULL REFERENCES pairs, mode TEXT NOT NULL, name TEXT NOT NULL,
        question TEXT NOT NULL, status TEXT NOT NULL, event_ms INTEGER NOT NULL,
        duration_ms INTEGER NOT NULL, required_from_ms INTEGER NOT NULL,
        required_to_ms INTEGER NOT NULL, position INTEGER NOT NULL
    );
    CREATE TABLE clips (
        clip_id TEXT PRIMARY KEY, file TEXT NOT NULL, samples INTEGER NOT NULL,
        duration_ms INTEGER NOT NULL, lufs REAL NOT NULL, true_peak_db REAL NOT NULL
    );
    CREATE TABLE candidates (
        comparison_id TEXT NOT NULL REFERENCES comparisons, slot INTEGER NOT NULL,
        label TEXT NOT NULL, available INTEGER NOT NULL, reason TEXT, plan_id TEXT,
        same_as TEXT, clip_id TEXT REFERENCES clips, detail TEXT NOT NULL,
        PRIMARY KEY (comparison_id, slot)
    );
    CREATE TABLE sessions (
        session_id TEXT PRIMARY KEY, comparison_id TEXT NOT NULL REFERENCES comparisons,
        reviewer TEXT NOT NULL, take INTEGER NOT NULL, synthetic INTEGER NOT NULL DEFAULT 0,
        created TEXT NOT NULL, revision INTEGER NOT NULL DEFAULT 0, updated TEXT NOT NULL,
        UNIQUE (comparison_id, reviewer, take)
    );
    CREATE TABLE assignments (
        token TEXT PRIMARY KEY, session_id TEXT NOT NULL REFERENCES sessions,
        position INTEGER NOT NULL, slot INTEGER NOT NULL, suggested_first INTEGER NOT NULL,
        UNIQUE (session_id, position), UNIQUE (session_id, slot)
    );
    CREATE TABLE review_events (
        seq INTEGER PRIMARY KEY AUTOINCREMENT, session_id TEXT NOT NULL REFERENCES sessions,
        event_id TEXT NOT NULL, type TEXT NOT NULL, payload TEXT NOT NULL, digest TEXT NOT NULL,
        revision INTEGER NOT NULL, received TEXT NOT NULL,
        UNIQUE (session_id, event_id)
    );
    CREATE TABLE submissions (
        session_id TEXT PRIMARY KEY REFERENCES sessions, submitted TEXT NOT NULL,
        status TEXT NOT NULL, state TEXT NOT NULL
    );
    CREATE TABLE jobs (
        job_id TEXT PRIMARY KEY, a TEXT NOT NULL, b TEXT NOT NULL, status TEXT NOT NULL,
        step TEXT NOT NULL, reason TEXT, comparison_id TEXT, attempts INTEGER NOT NULL,
        created TEXT NOT NULL, updated TEXT NOT NULL
    );
    CREATE INDEX events_by_session ON review_events (session_id, seq);
    """,
]


class NotFound(LookupError):
    pass


class BadEvent(ValueError):
    pass


class Conflict(RuntimeError):
    """The session moved on, or an event ID was used twice. Carries the current state."""

    def __init__(self, message: str, current: dict[str, Any] | None = None):
        super().__init__(message)
        self.current = current


# --------------------------------------------------------------------------- state from events


def blank_state(tokens: list[str]) -> dict[str, Any]:
    return {
        "status": "draft",
        "arms": {
            t: {
                "marks": dict.fromkeys(MARKS, False),
                "reasons": [],
                "note": "",
                "played": [],
                "plays": 0,
            }
            for t in tokens
        },
        "bookmarks": [],
        "pair_fit": None,
        "note": "",
        "active": None,
        "position_ms": 0,
        "first_play": None,
        "revealed": False,
        "edited_unblinded": False,
        "submitted": False,
    }


def merge_spans(spans: list[list[int]], new: list[int]) -> list[list[int]]:
    out: list[list[int]] = []
    for lo, hi in sorted([*spans, new]):
        if out and lo <= out[-1][1] + 60:  # two reports of one stretch may miss a few ms
            out[-1][1] = max(out[-1][1], hi)
        else:
            out.append([lo, hi])
    return out


def covered(spans: list[list[int]], lo: int, hi: int) -> float:
    got = sum(max(0, min(b, hi) - max(a, lo)) for a, b in spans)
    return round(got / max(hi - lo, 1), 4)


def apply(state: dict[str, Any], kind: str, p: dict[str, Any]) -> None:
    """One accepted event onto the state. Every mark is its own switch: setting one never
    touches another, on this version or the others."""
    arm = state["arms"].get(p.get("arm"))
    if kind == "play_interval":
        arm["played"] = merge_spans(arm["played"], [p["start_ms"], p["end_ms"]])
        arm["plays"] += bool(p.get("starts"))
        state["first_play"] = state["first_play"] or p["arm"]
    elif kind == "position_changed":
        state["active"], state["position_ms"] = p["arm"], p["at_ms"]
    elif kind == "bookmark_added":
        row = {"id": p["id"], "arm": p["arm"], "at_ms": p["at_ms"], "reason": p.get("reason")}
        state["bookmarks"] = [b for b in state["bookmarks"] if b["id"] != p["id"]] + [row]
    elif kind == "bookmark_removed":
        state["bookmarks"] = [b for b in state["bookmarks"] if b["id"] != p["id"]]
    elif kind == "marks_changed":
        arm["marks"].update(p["marks"])
    elif kind == "reasons_changed":
        arm["reasons"] = sorted(set(p["reasons"]))
    elif kind == "note_changed":
        (arm if arm is not None else state)["note"] = p["text"]
    elif kind == "pair_fit_changed":
        state["pair_fit"] = p["fit"]
    elif kind == "submit":
        state["submitted"] = True
        marked = any(any(a["marks"].values()) for a in state["arms"].values())
        state["status"] = "completed" if marked else "submitted_blank"
    elif kind == "skip":
        state["status"] = "skipped"
    elif kind == "reveal":
        state["revealed"] = True
    if kind in EDITS:
        if state["revealed"]:
            state["edited_unblinded"] = True
        if state["status"] == "skipped":
            state["status"] = "draft"


def check(kind: str, p: dict[str, Any], state: dict[str, Any], duration_ms: int) -> dict[str, Any]:
    """The event's payload with only known fields, or BadEvent."""

    def whole(key: str, top: int) -> int:
        x = p.get(key)
        if isinstance(x, bool) or not isinstance(x, int | float) or not 0 <= x <= top + 300:
            raise BadEvent(f"{key} must be a time inside the clip")
        return min(int(x), top)

    def text(key: str, top: int) -> str:
        x = p.get(key)
        if not isinstance(x, str) or len(x) > top:
            raise BadEvent(f"{key} must be text of at most {top} characters")
        return x

    if kind not in EDITS | STEPS | ADDS:
        raise BadEvent(f"unknown event {kind!r}")
    arm = p.get("arm")
    needs_arm = kind not in STEPS | {"note_changed", "pair_fit_changed", "bookmark_removed"}
    if (needs_arm or arm is not None) and arm not in state["arms"]:
        raise BadEvent("this version isn't part of the session")
    out: dict[str, Any] = {"arm": arm} if arm is not None else {}
    if kind == "play_interval":
        out |= {"start_ms": whole("start_ms", duration_ms), "end_ms": whole("end_ms", duration_ms)}
        wall = p.get("wall_ms")
        if out["end_ms"] <= out["start_ms"]:
            raise BadEvent("an interval must end after it starts")
        if isinstance(wall, bool) or not isinstance(wall, int | float):
            raise BadEvent("wall_ms must say how long the stretch took to play")
        if out["end_ms"] - out["start_ms"] > 1.1 * wall + 500:
            raise BadEvent("more was reported than can have been played in that time")
        out["wall_ms"], out["starts"] = int(wall), bool(p.get("starts"))
    elif kind == "position_changed":
        out["at_ms"] = whole("at_ms", duration_ms)
    elif kind == "bookmark_added":
        out |= {"id": text("id", 64), "at_ms": whole("at_ms", duration_ms)}
        reason = p.get("reason")
        if reason is not None and reason not in REASONS:
            raise BadEvent("unknown reason")
        out["reason"] = reason
    elif kind == "bookmark_removed":
        out["id"] = text("id", 64)
    elif kind == "marks_changed":
        marks = p.get("marks")
        if not isinstance(marks, dict) or not marks or not set(marks) <= set(MARKS):
            raise BadEvent("marks are bad, good and best")
        if not all(isinstance(v, bool) for v in marks.values()):
            raise BadEvent("a mark is on or off")
        out["marks"] = marks
    elif kind == "reasons_changed":
        reasons = p.get("reasons")
        if not isinstance(reasons, list) or not all(r in REASONS for r in reasons):
            raise BadEvent("unknown reason")
        out["reasons"] = sorted(set(reasons))
    elif kind == "note_changed":
        out["text"] = text("text", NOTE_MAX)
    elif kind == "pair_fit_changed":
        if p.get("fit") not in (*FITS, None):
            raise BadEvent("pair fit is yes, unsure or no")
        out["fit"] = p.get("fit")
    elif kind == "submit" and state["submitted"]:
        raise BadEvent("this review is already submitted")
    elif kind == "skip" and state["submitted"]:
        raise BadEvent("a submitted review can't be skipped")
    elif kind == "reveal" and not state["submitted"]:
        raise BadEvent("submit first: the versions are shown after that")
    return out


# --------------------------------------------------------------------------- store


class Store:
    def __init__(self, lab_root: Path):
        self.path = Path(lab_root) / DB_NAME
        self.path.parent.mkdir(parents=True, exist_ok=True)
        with self._db() as db:
            db.execute(
                "CREATE TABLE IF NOT EXISTS schema_migrations (version INTEGER PRIMARY KEY, "
                "applied TEXT NOT NULL)"
            )
            done = {r[0] for r in db.execute("SELECT version FROM schema_migrations")}
            if done - set(range(1, len(MIGRATIONS) + 1)):
                raise RuntimeError(f"{self.path} was written by a newer version of rdj")
            for n, sql in enumerate(MIGRATIONS, 1):
                if n not in done:
                    for part in filter(str.strip, sql.split(";")):
                        db.execute(part)
                    db.execute("INSERT INTO schema_migrations VALUES (?, ?)", (n, lab.now()))

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        """One transaction: all of it is stored, or nothing."""
        db = sqlite3.connect(self.path, timeout=15, isolation_level=None)
        db.row_factory = sqlite3.Row
        try:
            db.execute("PRAGMA foreign_keys = ON")
            db.execute("PRAGMA synchronous = FULL")
            db.execute("BEGIN IMMEDIATE")
            yield db
            db.execute("COMMIT")
        except BaseException:
            if db.in_transaction:
                db.execute("ROLLBACK")
            raise
        finally:
            db.close()

    def backup(self, dest: Path) -> None:
        dest.parent.mkdir(parents=True, exist_ok=True)
        src, out = sqlite3.connect(self.path), sqlite3.connect(dest)
        try:
            src.backup(out)
        finally:
            src.close()
            out.close()

    # ---- sets

    def add_set(self, data: dict[str, Any]) -> int:
        """Register a set's comparisons; those already known are left as they are."""
        new = 0
        with self._db() as db:
            n = db.execute("SELECT COUNT(*) FROM comparisons").fetchone()[0]
            run_id = lab.digest({"set": data["set"], "created": data["created"]})[:16]
            db.execute(
                "INSERT OR IGNORE INTO runs VALUES (?, ?, ?, ?, ?)",
                (
                    run_id,
                    data["set"],
                    data.get("cohort", "exploratory"),
                    json.dumps(data.get("source", {}), sort_keys=True),
                    data["created"],
                ),
            )
            for c in data["comparisons"]:
                cid = c["comparison_id"]
                known = "SELECT 1 FROM comparisons WHERE comparison_id = ?"
                if db.execute(known, (cid,)).fetchone():
                    continue
                pair_id = lab.digest({"a": c["a"], "b": c["b"]})[:16]
                db.execute(
                    "INSERT OR IGNORE INTO pairs VALUES (?, ?, ?, ?, ?)",
                    (pair_id, c["a"], c["b"], c["a_label"], c["b_label"]),
                )
                db.execute(
                    "INSERT INTO comparisons VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
                    (
                        cid,
                        run_id,
                        pair_id,
                        c["mode"],
                        c["name"],
                        c["question"],
                        c["status"],
                        c["event_ms"],
                        c["duration_ms"],
                        *c["required_ms"],
                        n + new,
                    ),
                )
                for slot, x in enumerate(c["arms"]):
                    clip = x.get("clip")
                    if clip:
                        keys = ("sha256", "file", "samples", "duration_ms", "lufs", "true_peak_db")
                        db.execute(
                            "INSERT OR IGNORE INTO clips VALUES (?, ?, ?, ?, ?, ?)",
                            tuple(clip[k] for k in keys),
                        )
                    db.execute(
                        "INSERT INTO candidates VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                        (
                            cid,
                            slot,
                            x["label"],
                            int(x["available"]),
                            x.get("reason"),
                            x.get("plan_id"),
                            x.get("same_as"),
                            clip["sha256"] if clip else None,
                            json.dumps(x, sort_keys=True),
                        ),
                    )
                new += 1
        return new

    def comparisons(self, reviewer: str | None = None) -> list[dict[str, Any]]:
        """What can be reviewed, without saying what is being compared."""
        with self._db() as db:
            rows = db.execute(
                "SELECT c.*, p.a_label, p.b_label, r.set_name FROM comparisons c "
                "JOIN pairs p USING (pair_id) JOIN runs r USING (run_id) ORDER BY c.position"
            ).fetchall()
            out = []
            for r in rows:
                have = db.execute(
                    "SELECT COUNT(*) FROM candidates WHERE comparison_id = ? AND available",
                    (r["comparison_id"],),
                ).fetchone()[0]
                last = db.execute(
                    "SELECT session_id FROM sessions WHERE comparison_id = ? AND reviewer = ? "
                    "ORDER BY take DESC LIMIT 1",
                    (r["comparison_id"], reviewer or ""),
                ).fetchone()
                status = self._load(db, last[0])["state"]["status"] if last else "new"
                out.append(
                    {
                        "comparison_id": r["comparison_id"],
                        "set": r["set_name"],
                        "mode": r["mode"],
                        "pair": {"a": r["a_label"], "b": r["b_label"]},
                        "duration_ms": r["duration_ms"],
                        "versions": have,
                        "available": have >= 2,
                        "session_id": last[0] if last else None,
                        "status": status,
                    }
                )
            return out

    def tracks(self) -> dict[str, tuple[str, str]]:
        """The two songs of every comparison, for their covers."""
        with self._db() as db:
            rows = db.execute(
                "SELECT comparison_id, a, b FROM comparisons JOIN pairs USING (pair_id)"
            )
            return {r["comparison_id"]: (r["a"], r["b"]) for r in rows}

    # ---- sessions

    def open(
        self,
        comparison_id: str,
        reviewer: str,
        again: bool = False,
        synthetic: bool = False,
        rng: random.Random | None = None,
    ) -> dict[str, Any]:
        """The reviewer's session on a comparison: the one they have, or a new one with its own
        random order. `again` starts another take of a finished one."""
        if not REVIEWER.match(reviewer or ""):
            raise BadEvent("a reviewer name is 1-24 lower-case letters, digits, - or _")
        rng = rng or random.SystemRandom()
        with self._db() as db:
            c = db.execute(
                "SELECT * FROM comparisons WHERE comparison_id = ?", (comparison_id,)
            ).fetchone()
            if c is None:
                raise NotFound("no such comparison")
            last = db.execute(
                "SELECT session_id, take FROM sessions WHERE comparison_id = ? AND reviewer = ? "
                "ORDER BY take DESC LIMIT 1",
                (comparison_id, reviewer),
            ).fetchone()
            if last and not (again and self._load(db, last["session_id"])["state"]["submitted"]):
                return self._view(db, last["session_id"])
            slots = db.execute(
                "SELECT slot, available FROM candidates WHERE comparison_id = ? ORDER BY slot",
                (comparison_id,),
            ).fetchall()
            if sum(s["available"] for s in slots) < 2:
                raise Conflict("this comparison has fewer than two playable versions")
            order = self._order(db, reviewer, len(slots), rng)
            playable = [k for k, slot in enumerate(order) if slots[slot]["available"]]
            first = self._first(db, reviewer, playable, rng)
            sid, at = secrets.token_hex(12), lab.now()
            take = last["take"] + 1 if last else 1
            db.execute(
                "INSERT INTO sessions VALUES (?, ?, ?, ?, ?, ?, 0, ?)",
                (sid, comparison_id, reviewer, take, int(synthetic), at, at),
            )
            for k, slot in enumerate(order):
                db.execute(
                    "INSERT INTO assignments VALUES (?, ?, ?, ?, ?)",
                    (secrets.token_urlsafe(18), sid, k, slot, int(k == first)),
                )
            return self._view(db, sid)

    @staticmethod
    def _order(db, reviewer: str, n: int, rng) -> tuple[int, ...]:
        """One of the orders this reviewer has had least often, at random."""
        used: dict[tuple[int, ...], int] = {p: 0 for p in itertools.permutations(range(n))}
        rows = db.execute(
            "SELECT s.session_id, a.slot FROM sessions s JOIN assignments a USING (session_id) "
            "WHERE s.reviewer = ? ORDER BY s.session_id, a.position",
            (reviewer,),
        ).fetchall()
        for _, group in itertools.groupby(rows, key=lambda r: r["session_id"]):
            key = tuple(r["slot"] for r in group)
            if key in used:
                used[key] += 1
        least = min(used.values())
        return rng.choice([p for p, k in sorted(used.items()) if k == least])

    @staticmethod
    def _first(db, reviewer: str, playable: list[int], rng) -> int:
        rows = db.execute(
            "SELECT a.position, COUNT(*) AS n FROM sessions s JOIN assignments a "
            "USING (session_id) WHERE s.reviewer = ? AND a.suggested_first GROUP BY a.position",
            (reviewer,),
        ).fetchall()
        used = {r["position"]: r["n"] for r in rows}
        least = min(used.get(k, 0) for k in playable)
        return rng.choice([k for k in playable if used.get(k, 0) == least])

    def _load(self, db, session_id: str) -> dict[str, Any]:
        s = db.execute("SELECT * FROM sessions WHERE session_id = ?", (session_id,)).fetchone()
        if s is None:
            raise NotFound("no such session")
        arms = db.execute(
            "SELECT a.*, c.label, c.available, c.reason, c.detail, c.plan_id, c.clip_id, c.same_as "
            "FROM assignments a JOIN candidates c ON c.slot = a.slot AND c.comparison_id = ? "
            "WHERE a.session_id = ? ORDER BY a.position",
            (s["comparison_id"], session_id),
        ).fetchall()
        state = blank_state([a["token"] for a in arms])
        for e in db.execute(
            "SELECT type, payload FROM review_events WHERE session_id = ? ORDER BY seq",
            (session_id,),
        ):
            apply(state, e["type"], json.loads(e["payload"]))
        c = db.execute(
            "SELECT c.*, p.a_label, p.b_label FROM comparisons c JOIN pairs p USING (pair_id) "
            "WHERE comparison_id = ?",
            (s["comparison_id"],),
        ).fetchone()
        for a in arms:
            x = state["arms"][a["token"]]
            x["coverage"] = covered(x["played"], c["required_from_ms"], c["required_to_ms"])
            x["heard"] = x["coverage"] >= HEARD_SHARE
        playable = [a["token"] for a in arms if a["available"]]
        state["complete"] = len(playable) == len(arms) and all(
            state["arms"][t]["heard"] for t in playable
        )
        return {"session": s, "arms": arms, "comparison": c, "state": state}

    def _view(self, db, session_id: str) -> dict[str, Any]:
        """What the browser gets. Nothing here tells the versions apart before the reveal."""
        got = self._load(db, session_id)
        s, c, state = got["session"], got["comparison"], got["state"]
        arms = []
        for a in got["arms"]:
            row = {
                "arm": a["token"],
                "name": NAMES[a["position"]],
                "available": bool(a["available"]),
                "media_url": f"/api/review/media/{a['token']}" if a["available"] else None,
                "suggested_first": bool(a["suggested_first"]),
            }
            if state["revealed"]:
                row["reveal"] = _reveal(a)
            arms.append(row)
        return {
            "session_id": s["session_id"],
            "comparison_id": s["comparison_id"],
            "reviewer": s["reviewer"],
            "take": s["take"],
            "mode": c["mode"],
            "pair": {"a": c["a_label"], "b": c["b_label"]},
            "duration_ms": c["duration_ms"],
            "event_ms": c["event_ms"],
            "required_ms": [c["required_from_ms"], c["required_to_ms"]],
            "question": c["question"] if state["submitted"] else None,
            "arms": arms,
            "revision": s["revision"],
            "state": state,
        }

    def session(self, session_id: str) -> dict[str, Any]:
        with self._db() as db:
            return self._view(db, session_id)

    def event(self, session_id: str, e: dict[str, Any]) -> dict[str, Any]:
        """Store one event and return the session as it is now."""
        event_id, kind = e.get("event_id"), e.get("type")
        if not isinstance(event_id, str) or not EVENT_ID.match(event_id):
            raise BadEvent("event_id must be 6-64 letters, digits, - or _")
        if not isinstance(kind, str):
            raise BadEvent("an event has a type")
        body = {k: v for k, v in e.items() if k not in ("event_id", "type", "expected_revision")}
        sent = lab.digest({"type": kind, "body": body})
        with self._db() as db:
            got = self._load(db, session_id)
            old = db.execute(
                "SELECT digest FROM review_events WHERE session_id = ? AND event_id = ?",
                (session_id, event_id),
            ).fetchone()
            if old is not None:
                if old["digest"] != sent:
                    raise Conflict("this event ID was used before", self._view(db, session_id))
                return self._view(db, session_id) | {"repeated": True}
            payload = check(kind, body, got["state"], got["comparison"]["duration_ms"])
            revision = got["session"]["revision"]
            if kind in EDITS | STEPS:
                if e.get("expected_revision") != revision:
                    raise Conflict(
                        "the review changed in another window", self._view(db, session_id)
                    )
                revision += 1
            at = lab.now()
            stored = json.dumps(payload, sort_keys=True)
            db.execute(
                "INSERT INTO review_events (session_id, event_id, type, payload, digest, "
                "revision, received) VALUES (?, ?, ?, ?, ?, ?, ?)",
                (session_id, event_id, kind, stored, sent, revision, at),
            )
            db.execute(
                "UPDATE sessions SET revision = ?, updated = ? WHERE session_id = ?",
                (revision, at, session_id),
            )
            if kind == "submit":
                state = self._load(db, session_id)["state"]
                db.execute(
                    "INSERT INTO submissions VALUES (?, ?, ?, ?)",
                    (session_id, at, state["status"], json.dumps(state, sort_keys=True)),
                )
            return self._view(db, session_id)

    def media(self, token: str) -> str | None:
        with self._db() as db:
            row = db.execute(
                "SELECT k.file FROM assignments a JOIN sessions s USING (session_id) "
                "JOIN candidates c ON c.comparison_id = s.comparison_id AND c.slot = a.slot "
                "JOIN clips k USING (clip_id) WHERE a.token = ?",
                (token,),
            ).fetchone()
            return row["file"] if row else None

    # ---- everything, for export and analysis

    def records(self) -> list[dict[str, Any]]:
        """Every session with its comparison, assignment, events, state and first submission."""
        with self._db() as db:
            out = []
            ids = db.execute("SELECT session_id FROM sessions ORDER BY created, rowid").fetchall()
            for (sid,) in ids:
                got = self._load(db, sid)
                c = got["comparison"]
                one = (
                    ("run", "SELECT * FROM runs WHERE run_id = ?", c["run_id"]),
                    ("pair", "SELECT * FROM pairs WHERE pair_id = ?", c["pair_id"]),
                )
                sub = db.execute(
                    "SELECT * FROM submissions WHERE session_id = ?", (sid,)
                ).fetchone()
                events = db.execute(
                    "SELECT * FROM review_events WHERE session_id = ? ORDER BY seq", (sid,)
                ).fetchall()
                out.append(
                    {
                        "session": dict(got["session"]),
                        "comparison": dict(c),
                        **{k: dict(db.execute(q, (v,)).fetchone()) for k, q, v in one},
                        "arms": [dict(a) for a in got["arms"]],
                        "state": got["state"],
                        "submission": dict(sub) | {"state": json.loads(sub["state"])}
                        if sub
                        else None,
                        "events": [dict(e) | {"payload": json.loads(e["payload"])} for e in events],
                    }
                )
            return out

    def restore(
        self,
        comparisons: list[dict[str, Any]],
        rows: list[dict[str, Any]],
        events: dict[str, list[dict[str, Any]]],
    ) -> None:
        """Fill an empty database from an export (`review_export.reimport`). Songs and media
        tokens are the export's pseudonyms, so nothing in it can be played."""
        with self._db() as db:
            if db.execute("SELECT COUNT(*) FROM comparisons").fetchone()[0]:
                raise RuntimeError("an export is only read into an empty database")
            for n, c in enumerate(comparisons):
                self._restore_comparison(db, n, c)
            for r in rows:
                self._restore_session(db, r, events.get(r["review_id"], []))

    @staticmethod
    def _restore_comparison(db, n: int, c: dict[str, Any]) -> None:
        a, b = c["tracks"]
        run = (c["set"], c["set"], c["cohort"])
        db.execute("INSERT OR IGNORE INTO runs VALUES (?, ?, ?, '{}', '')", run)
        db.execute("INSERT OR IGNORE INTO pairs VALUES (?, ?, ?, ?, ?)", (c["pair_id"], a, b, a, b))
        keys = ("mode", "name", "question", "status", "event_ms", "duration_ms")
        keys += ("required_from_ms", "required_to_ms")
        db.execute(
            "INSERT INTO comparisons VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)",
            (c["comparison_id"], c["set"], c["pair_id"], *(c[k] for k in keys), n),
        )
        for x in c["arms"]:
            m, clip = x["measured"], x["clip"]
            plan_id = m["plan"]["plan_id"] if m["available"] else None
            if clip:
                db.execute("INSERT OR IGNORE INTO clips VALUES (?, '', 0, 0, 0, 0)", (clip,))
            about = (x["label"], int(m["available"]), m.get("reason"), plan_id, x["same_as"], clip)
            db.execute(
                "INSERT INTO candidates VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)",
                (c["comparison_id"], x["slot"], *about, json.dumps(m, sort_keys=True)),
            )

    def _restore_session(self, db, r: dict[str, Any], events: list[dict[str, Any]]) -> None:
        sid, at = r["review_id"], r["created"]
        who = (r["comparison_id"], r["reviewer"], r["take"], int(r["synthetic"]))
        db.execute(
            "INSERT INTO sessions VALUES (?, ?, ?, ?, ?, ?, ?, ?)",
            (sid, *who, at, r["revision"], at),
        )
        token = {a["name"]: f"{sid}-{a['name']}" for a in r["arms"]}
        for a in r["arms"]:
            first = int(a["name"] == r["suggested_first"])
            db.execute(
                "INSERT INTO assignments VALUES (?, ?, ?, ?, ?)",
                (token[a["name"]], sid, NAMES.index(a["name"]), a["slot"], first),
            )
        for e in events:
            p = dict(e["payload"])
            if "arm" in p:
                p["arm"] = token[p["arm"]]
            about = (e["event_id"], e["type"], json.dumps(p, sort_keys=True))
            db.execute(
                "INSERT INTO review_events (session_id, event_id, type, payload, digest, "
                "revision, received) VALUES (?, ?, ?, ?, '', ?, ?)",
                (sid, *about, e["revision"], e["received"]),
            )
            if e["type"] == "submit":
                state = self._load(db, sid)["state"]
                db.execute(
                    "INSERT INTO submissions VALUES (?, ?, ?, ?)",
                    (sid, e["received"], state["status"], json.dumps(state)),
                )

    # ---- render jobs

    def add_job(self, a: str, b: str) -> dict[str, Any]:
        """Ask for a comparison of this ordered pair; a job already waiting or running for it is
        returned instead of a second one."""
        with self._db() as db:
            row = db.execute(
                "SELECT * FROM jobs WHERE a = ? AND b = ? AND status IN ('queued', 'running')",
                (a, b),
            ).fetchone()
            if row is None:
                jid, at = secrets.token_hex(8), lab.now()
                db.execute(
                    "INSERT INTO jobs VALUES (?, ?, ?, 'queued', 'waiting', NULL, NULL, 0, ?, ?)",
                    (jid, a, b, at, at),
                )
                row = db.execute("SELECT * FROM jobs WHERE job_id = ?", (jid,)).fetchone()
            return dict(row)

    def job(self, job_id: str) -> dict[str, Any]:
        with self._db() as db:
            row = db.execute("SELECT * FROM jobs WHERE job_id = ?", (job_id,)).fetchone()
            if row is None:
                raise NotFound("no such job")
            return dict(row)

    def update_job(self, job_id: str, **fields: Any) -> None:
        if not set(fields) <= {"status", "step", "reason", "comparison_id"}:
            raise ValueError("unknown job field")
        with self._db() as db:
            sets = ", ".join(f"{k} = ?" for k in fields)
            db.execute(
                f"UPDATE jobs SET {sets}, updated = ? WHERE job_id = ?",
                (*fields.values(), lab.now(), job_id),
            )

    def next_job(self) -> dict[str, Any] | None:
        """Take the oldest waiting job."""
        with self._db() as db:
            row = db.execute(
                "SELECT * FROM jobs WHERE status = 'queued' ORDER BY created, rowid LIMIT 1"
            ).fetchone()
            if row is None:
                return None
            db.execute(
                "UPDATE jobs SET status = 'running', attempts = attempts + 1, updated = ? "
                "WHERE job_id = ?",
                (lab.now(), row["job_id"]),
            )
            return dict(row) | {"status": "running", "attempts": row["attempts"] + 1}

    def recover_jobs(self, most: int = 2) -> None:
        """After a restart: jobs cut off while running go back to the queue, at most twice."""
        with self._db() as db:
            db.execute(
                "UPDATE jobs SET status = CASE WHEN attempts >= ? THEN 'failed' ELSE 'queued' "
                "END, reason = 'the engine stopped while rendering', step = 'waiting' "
                "WHERE status = 'running'",
                (most,),
            )


def _reveal(a: Any) -> dict[str, Any]:
    """What a version was, for after the submission. Labels and measurements, no paths."""
    d = json.loads(a["detail"])
    if not a["available"]:
        return {"label": a["label"], "reason": a["reason"]}
    plan, dx = d["plan"], d["diagnostics"]
    return {
        "label": a["label"],
        "same_as": a["same_as"],
        "why": plan.get("why", ""),
        "move": plan.get("move"),
        "faults": dx["faults"],
        "unverified": dx["unverified"],
        "critic": {"version": d["critic"]["version"], "faults": d["critic"]["faults"]},
    }
