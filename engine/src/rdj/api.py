"""Engine HTTP API (ENG-007, D5): what the web app's `ApiMusicEngine` talks to.

Stateless: the listening session (current song, queue, history) lives in the browser, as it does
in `MockMusicEngine`. The engine answers questions about the library and renders transitions:

    GET /api/health                          counts, planner version
    GET /api/tracks?q=&limit=                the selection, or a search in it
    GET /api/tracks/{id}                     one track
    GET /api/tracks/{id}/next?k=&direction=  the best plan into each other track, best first
    GET /api/transition?a=&b=&after_s=&direction=
                                             the best A → B plan whose segment starts after
                                             `after_s` (A's time), rendered; with the splice
                                             points and the URLs of A, B and the segment
    GET /api/audio/{id}                      a track's original file (Range requests work)
    GET /api/segments/{plan_id}              a rendered segment (16-bit WAV)
    GET /api/arena/sets                      battle sets (ENG-026)
    GET /api/arena/sets/{set_id}             one set's battle list
    GET /api/arena/sets/{set_id}/clips/{f}   a battle clip
    POST /api/arena/votes                    a vote, checked against its battle (422 if not)
    /api/review/...                          the listening room (WEB-12), see `review_api.py`

The browser plays A's original up to `render.a_until_s`, then the segment, then B's original
from `render.b_from_s` (D5). Segments are cached in `<library>/_mixes/` by plan ID.

It serves copyrighted audio, so `rdj serve` binds to 127.0.0.1 and allows only the local web
app's origin. FastAPI and uvicorn are the `api` extra, imported only here.
"""

from __future__ import annotations

import json
import re
import threading
from collections import OrderedDict
from pathlib import Path
from typing import Any

from rdj import arena, planner, render
from rdj.ingest import select_tracks
from rdj.labels import load_labels
from rdj.store import Library

DEFAULT_ORIGINS = ("http://localhost:3000", "http://127.0.0.1:3000")
LEAD_S = 6.0  # a transition is only offered if its segment starts this long after `after_s`
NEXT_CACHE = 64  # next-song lists kept in memory (each takes ~2 s for 1,111 tracks)
MEDIA_TYPES = {
    ".mp3": "audio/mpeg",
    ".flac": "audio/flac",
    ".wav": "audio/wav",
    ".m4a": "audio/mp4",
    ".ogg": "audio/ogg",
    ".opus": "audio/ogg",
}
PLAN_ID = re.compile(r"^[0-9a-f]{16}$")
CLIP_NAME = re.compile(r"^[0-9a-f]{12}-[0-9a-f]{16}\.(opus|wav)$")


class Catalog:
    """The selection's tracks, loaded once: records, labels and planner views."""

    def __init__(self, library_root: Path, songs_root: Path, selection: str):
        self.library = Library(Path(library_root))
        self.songs_root = Path(songs_root)
        self.records = {r["track_id"]: r for r in self.library.iter_tracks()}
        labels = load_labels(self.library)
        self.views: dict[str, planner.TrackView] = {}
        for rec in select_tracks(self.library, selection):
            try:
                self.views[rec["track_id"]] = planner.load_view(
                    self.library, rec["track_id"], labels
                )
            except planner.MissingAnalysis:
                continue
        levels = {tid: sum(v.rms_db) / len(v.rms_db) for tid, v in self.views.items() if v.rms_db}
        ranked = sorted(levels, key=levels.get)
        n = max(len(ranked) - 1, 1)
        # Energy for the UI's 0-100 meter: the track's rank by mean per-bar level in the
        # selection. A placeholder until there is a real energy feature.
        self.energy = {tid: round(100 * i / n) for i, tid in enumerate(ranked)}
        self._next: OrderedDict[tuple[str, str], list[planner.Plan]] = OrderedDict()
        self._lock = threading.Lock()

    def track(self, tid: str) -> dict[str, Any]:
        v, rec = self.views[tid], self.records[tid]
        duration = v.duration_s
        if duration is None and v.downbeats:
            duration = v.downbeats[-1] + 240.0 / v.bpm
        return {
            "id": tid,
            "title": rec.get("title", ""),
            "artist": rec.get("artists", ""),
            "album": rec.get("album") or "",
            "duration_s": round(float(duration or 0.0), 2),
            "bpm": round(v.bpm, 1),
            "camelot": v.camelot,
            "key_confidence": round(v.key_confidence, 3),
            "lufs": v.lufs,
            "energy": self.energy.get(tid, 50),
            "scene": v.labels.scene,
            "mixed_language": v.labels.mixed_language,
        }

    def search(self, q: str, limit: int) -> list[dict[str, Any]]:
        q = q.strip().lower()
        hits = []
        for tid in self.views:
            rec = self.records[tid]
            text = f"{rec.get('artists', '')} - {rec.get('title', '')} - {rec.get('album', '')}"
            if not q or q in text.lower():
                hits.append((text.lower(), tid))
        return [self.track(tid) for _, tid in sorted(hits)[:limit]]

    def next_plans(self, tid: str, k: int, direction: str) -> list[planner.Plan]:
        key = (tid, direction)
        with self._lock:
            if key in self._next:
                self._next.move_to_end(key)
                return self._next[key][:k]
        plans = planner.next_tracks(self.views[tid], list(self.views.values()), 64, direction)
        with self._lock:
            self._next[key] = plans
            while len(self._next) > NEXT_CACHE:
                self._next.popitem(last=False)
        return plans[:k]

    def transition(self, a: str, b: str, after_s: float, direction: str) -> dict[str, Any]:
        va, vb = self.views[a], self.views[b]
        plans = planner.plan_pair(va, vb, direction)  # RouteBlocked for a forbidden pair
        beat = 60.0 / va.bpm
        lead = after_s + LEAD_S

        def starts(p) -> float:  # where the plan's segment starts in A (blends start early)
            first = min(x.start_beat for x in p.primitives)
            return p.exit.time_s + (min(first, 0.0) - render.PRE_BEATS - 1) * beat

        usable = [p for p in plans if starts(p) >= lead]
        if not usable:
            raise LookupError(f"no exit left in A after {after_s:.0f} s")
        plan = usable[0]
        path = render.mix_path(self.library.root, plan, "segment")
        side = path.with_suffix(".json")
        if not (path.exists() and side.exists()):
            da = render.load_deck(self.songs_root, self.records[a], va.bpm, va.lufs, va.stamps)
            db = render.load_deck(self.songs_root, self.records[b], vb.bpm, vb.lufs, vb.stamps)
            r = render.render(plan, da, db)
            render.write_wav(path, plan, r, r.segment, {"kind": "segment"})
        info = json.loads(side.read_text(encoding="utf-8"))["render"]
        return {
            "plan": plan.to_dict(),
            "render": info,
            "a": self.track(a),
            "b": self.track(b),
            "a_url": f"/api/audio/{a}",
            "b_url": f"/api/audio/{b}",
            "segment_url": f"/api/segments/{plan.plan_id}",
        }

    def segment_path(self, plan_id: str) -> Path | None:
        if not PLAN_ID.match(plan_id):
            return None
        found = sorted((self.library.root / "_mixes").glob(f"*/*-{plan_id}-segment.wav"))
        return found[0] if found else None

    def audio_path(self, tid: str) -> Path:
        return self.songs_root / self.records[tid]["primary_source"]["path"]


def _plan_summary(p: planner.Plan) -> dict[str, Any]:
    f = p.features
    return {
        "plan_id": p.plan_id,
        "move": p.move,
        "score": p.score,
        "why": p.why,
        "components": p.components,
        "bpm_gap_pct": f["bpm_gap_pct"],
        "tempo_fold": f["tempo_fold"],
        "camelot_distance": f["camelot_distance"],
        "energy_delta_db": f["energy_delta_db"],
        "exit_s": p.exit.time_s,
        "entry_s": p.entry.time_s,
    }


def create_app(
    library_root: Path,
    songs_root: Path,
    selection: str = "party",
    origins: tuple[str, ...] = DEFAULT_ORIGINS,
    lab_root: Path | None = None,
    device: str = "auto",
):
    from fastapi import Body, FastAPI, HTTPException, Query
    from fastapi.middleware.cors import CORSMiddleware
    from fastapi.responses import FileResponse

    cat = Catalog(library_root, songs_root, selection)
    app = FastAPI(title="Route DJ engine", version=planner.PLANNER_VERSION)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(origins),
        allow_methods=["GET", "POST"],
        allow_headers=["Range", "Content-Type"],
        expose_headers=["Content-Range", "Accept-Ranges", "Content-Length"],
    )

    def known(tid: str) -> str:
        if tid not in cat.views:
            raise HTTPException(404, f"no track {tid!r} in '{selection}'")
        return tid

    @app.get("/api/health")
    def health() -> dict[str, Any]:
        return {
            "ok": True,
            "tracks": len(cat.views),
            "selection": selection,
            "planner_version": planner.PLANNER_VERSION,
        }

    @app.get("/api/tracks")
    def tracks(q: str = "", limit: int = Query(50, ge=1, le=2000)) -> list[dict[str, Any]]:
        return cat.search(q, limit)

    @app.get("/api/tracks/{tid}")
    def track(tid: str) -> dict[str, Any]:
        return cat.track(known(tid))

    @app.get("/api/tracks/{tid}/next")
    def next_tracks(
        tid: str,
        k: int = Query(24, ge=1, le=64),
        direction: str = Query("hold", pattern="^(hold|up|down)$"),
    ) -> list[dict[str, Any]]:
        plans = cat.next_plans(known(tid), k, direction)
        return [{"track": cat.track(p.b), "plan": _plan_summary(p)} for p in plans]

    @app.get("/api/transition")
    def transition(
        a: str,
        b: str,
        after_s: float = Query(0.0, ge=0.0),
        direction: str = Query("hold", pattern="^(hold|up|down)$"),
    ) -> dict[str, Any]:
        try:
            return cat.transition(known(a), known(b), after_s, direction)
        except (planner.RouteBlocked, LookupError, render.StaleAnalysis) as exc:
            raise HTTPException(409, str(exc)) from exc

    @app.get("/api/audio/{tid}")
    def audio(tid: str):
        path = cat.audio_path(known(tid))
        if not path.exists():
            raise HTTPException(404, "audio file missing")
        return FileResponse(path, media_type=MEDIA_TYPES.get(path.suffix.lower(), "audio/mpeg"))

    @app.get("/api/segments/{plan_id}")
    def segment(plan_id: str):
        path = cat.segment_path(plan_id)
        if path is None:
            raise HTTPException(404, "no such segment")
        return FileResponse(path, media_type="audio/wav")

    @app.get("/api/arena/sets")
    def arena_sets() -> list[dict[str, Any]]:
        return arena.list_sets(cat.library.root)

    @app.get("/api/arena/sets/{set_id}")
    def arena_set(set_id: str) -> dict[str, Any]:
        data = arena.load_set(cat.library.root, set_id)
        if data is None:
            raise HTTPException(404, "no such set")
        return data

    @app.get("/api/arena/sets/{set_id}/clips/{name}")
    def arena_clip(set_id: str, name: str):
        if arena.load_set(cat.library.root, set_id) is None or not CLIP_NAME.match(name):
            raise HTTPException(404, "no such clip")
        path = arena.set_dir(cat.library.root, set_id) / "clips" / name
        if not path.exists():
            raise HTTPException(404, "no such clip")
        return FileResponse(path, media_type=MEDIA_TYPES[path.suffix])

    @app.post("/api/arena/votes")
    def arena_vote(sub: dict[str, Any] = Body(...)) -> dict[str, Any]:  # noqa: B008
        try:
            return arena.record_vote(cat.library.root, sub)
        except arena.BadVote as exc:
            raise HTTPException(422, str(exc)) from exc

    if lab_root is not None:  # the local listening room (WEB-12); never part of a public server
        from rdj import cards, review_api

        lab_library = Path(lab_root) / "library"

        def about(tid: str) -> dict[str, Any] | None:
            if tid not in cat.views:
                return None
            return cards.song(tid, cat.track(tid), lab_library)

        review_api.mount(
            app,
            lab_root,
            origins,
            known=lambda tid: tid in cat.views and (lab_library / tid).is_dir(),
            render=review_api.pair_renderer(lab_root, songs_root, device),
            about=about,
            cover=lambda tid: cards.cover(songs_root, cat.records[tid]),
        )

    return app
