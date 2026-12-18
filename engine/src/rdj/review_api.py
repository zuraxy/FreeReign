"""The listening room's API (WEB-12), part of `rdj serve` when there is an experiment root.

    GET  /api/review/pairs?reviewer=         comparisons, and where this listener is with each
    POST /api/review/jobs {a, b}             render three versions of an ordered pair
    GET  /api/review/jobs/{id}               queued, running, completed, partial, unavailable, failed
    POST /api/review/sessions {comparison_id, reviewer, again}   start or resume a review
    GET  /api/review/sessions/{id}           the review as it is now
    POST /api/review/sessions/{id}/events    one thing the listener did (`reviewdb.Store.event`)
    GET  /api/review/media/{token}           a version's clip (Range requests work)
    POST /api/review/duels/next {reviewer}   the next blind duel (`duels.py`) and the progress
    POST /api/review/duels/votes             a duel's answer; replies with the next one
    POST /api/review/duels/notes             a listener's notes on a duel; the last text counts
    GET  /api/review/duel-media/{token}      one side of a duel
    GET  /api/review/results                 counts over everything submitted
    POST /api/review/export {set, include_notes}   write a private export folder
    GET  /api/review/export/{name}           that folder as a zip

It is for this computer only: requests must name a loopback host, and writes must come from the
web app's own origin. Which version is which is never in a reply before the review is submitted
and the listener asks. Notes and names are not logged.
"""

from __future__ import annotations

import io
import logging
import re
import threading
import zipfile
from collections.abc import Callable
from datetime import UTC, datetime
from pathlib import Path
from typing import Any

from rdj import duels, review_export, reviewset
from rdj.reviewdb import BadEvent, Conflict, NotFound, Store

LOOPBACK = ("127.0.0.1", "localhost", "::1")
OWN_SET = "my-pairs"  # pairs the listener asked for
EXPORT_NAME = re.compile(r"^[0-9]{8}-[0-9]{6}-[0-9]{6}$")
TEST_PREFIX = "test-"  # listeners with such a name are never evidence
log = logging.getLogger("rdj.review")

Render = Callable[[str, str, Callable[[str], None]], dict[str, Any]]


class CantRender(Exception):
    """A pair that can't be compared, with a reason for the listener."""


def pair_renderer(lab_root: Path, songs_root: Path, device: str = "auto") -> Render:
    """Three planner versions of an ordered pair, from the experiment root's own library."""

    def render(a: str, b: str, step: Callable[[str], None]) -> dict[str, Any]:
        from rdj import buses, planner
        from rdj.critic import BeatTracker
        from rdj.device import resolve_device
        from rdj.labels import load_labels
        from rdj.store import Library

        lib = Library(Path(lab_root) / "library")
        labels = load_labels(lib)
        step("loading the songs")
        try:
            da = buses.load(lib, songs_root, a, labels)
            db = buses.load(lib, songs_root, b, labels)
            planner.plan_pair(da.view, db.view)
        except planner.RouteBlocked as e:
            raise CantRender(f"these songs can't follow each other: {e}") from e
        except planner.MissingAnalysis as e:
            raise CantRender("one of these songs isn't analyzed yet") from e
        tracker = BeatTracker(device=resolve_device(device))
        arms = []
        for n, version in enumerate(reviewset.PLANNERS, 1):
            step(f"making version {n} of 3")
            arms.append(reviewset.version_arm(version, da, db, tracker))
        step("matching length and loudness")
        return reviewset.compare(
            da,
            db,
            arms,
            reviewset.clips_dir(lab_root),
            "versions",
            "low",
            name=f"{a[:6]}-{b[:6]}",
            question="Which version would you keep in a set?",
        )

    return render


class Worker:
    """Renders asked-for pairs one at a time, in order, on its own thread. The queue is in the
    database, so a restart picks it up where it was."""

    def __init__(self, store: Store, lab_root: Path, render: Render):
        self.store, self.lab_root, self.render = store, lab_root, render
        self._lock = threading.Lock()
        self._running = False

    def wake(self) -> None:
        with self._lock:
            if not self._running:
                self._running = True
                threading.Thread(target=self._run, name="review-render", daemon=True).start()

    def _run(self) -> None:
        while True:
            with self._lock:
                job = self.store.next_job()
                if job is None:
                    self._running = False
                    return
            self._one(job)

    def _one(self, job: dict[str, Any]) -> None:
        jid = job["job_id"]
        try:
            entry = self.render(job["a"], job["b"], lambda s: self.store.update_job(jid, step=s))
            reviewset.add(self.lab_root, OWN_SET, [entry], cohort="exploratory")
            self.store.add_set(reviewset.load_set(self.lab_root, OWN_SET))
            status = {"ready": "completed"}.get(entry["status"], entry["status"])
            reason = None if status == "completed" else "not every version could be made"
            cid = entry["comparison_id"]
            self.store.update_job(jid, status=status, step="done", reason=reason, comparison_id=cid)
        except CantRender as e:
            self.store.update_job(jid, status="unavailable", step="done", reason=str(e))
        except Exception:
            log.exception("a comparison could not be rendered")
            self.store.update_job(
                jid,
                status="failed",
                step="done",
                reason="Rendering stopped with an error. Try again; the engine's window has details.",
            )


def mount(
    app,
    lab_root: Path,
    origins: tuple[str, ...],
    known: Callable[[str], bool] = lambda tid: False,
    render: Render | None = None,
    about: Callable[[str], dict[str, Any] | None] = lambda tid: None,
    cover: Callable[[str], tuple[bytes, str] | None] = lambda tid: None,
) -> Store:
    from fastapi import APIRouter, Body, Depends, HTTPException, Request
    from fastapi.responses import FileResponse, JSONResponse, Response

    lab_root = Path(lab_root)
    store = Store(lab_root)
    seen: dict[str, int] = {}

    def refresh() -> None:
        """Take in sets that were built since the last look."""
        for name in reviewset.list_sets(lab_root):
            stamp = reviewset.set_path(lab_root, name).stat().st_mtime_ns
            if seen.get(name) != stamp:
                store.add_set(reviewset.load_set(lab_root, name))
                seen[name] = stamp

    refresh()
    store.recover_jobs()
    worker = Worker(store, lab_root, render) if render else None
    if worker:
        worker.wake()

    def local(request) -> None:
        if request.url.hostname not in LOOPBACK:
            raise HTTPException(403, "the listening room only answers on this computer")
        if request.method != "GET" and request.headers.get("origin") not in origins:
            raise HTTPException(403, "this page may not change reviews")

    # FastAPI is imported in here, so it couldn't find the type by its name in this module
    local.__annotations__["request"] = Request

    api = APIRouter(prefix="/api/review", dependencies=[Depends(local)])
    body = Body(...)

    def answer(f: Callable[[], Any]) -> Any:
        try:
            return f()
        except NotFound as e:
            raise HTTPException(404, str(e)) from e
        except BadEvent as e:
            raise HTTPException(422, str(e)) from e
        except Conflict as e:
            detail = f"{e}: reload the current state and make the change again"
            return JSONResponse({"detail": detail, "current": e.current}, status_code=409)

    voting = threading.Lock()  # one vote file, many request threads

    def vote_answer(f: Callable[[], Any]) -> Any:
        try:
            return f()
        except duels.BadVote as e:
            raise HTTPException(422, str(e)) from e

    def arena(
        who: str, answered: str | None = None, sub: dict[str, Any] | None = None
    ) -> dict[str, Any]:
        """The next duel with its songs, and the result of the one just answered. `sub` may name
        the one set to ask about, what the listener skipped, and the duel they chose."""
        sub = sub or {}
        only = sub.get("set") if isinstance(sub.get("set"), str) else None
        skipped = sub.get("skipped") if isinstance(sub.get("skipped"), list) else []
        skipped = [x for x in skipped if isinstance(x, str)][:500]
        first = sub.get("first") if isinstance(sub.get("first"), str) else None
        got = duels.next_duel(lab_root, who, skipped, only, first)
        if got["duel"]:
            got["duel"]["songs"] = {k: about(t) for k, t in got["duel"]["tracks"].items()}
            for end in (got["duel"].get("ends") or {}).values():
                end["song"] = about(end["track"])
        got["result"] = duels.result(lab_root, who, answered) if answered else None
        return got

    @api.get("/covers/{tid}")
    def song_cover(tid: str):
        picture = cover(tid) if known(tid) else None
        if picture is None:
            raise HTTPException(404, "this song has no cover")
        headers = {"Cache-Control": "private, max-age=86400", "X-Content-Type-Options": "nosniff"}
        return Response(picture[0], media_type=picture[1], headers=headers)

    @api.get("/pairs")
    def pairs(reviewer: str = "") -> dict[str, Any]:
        refresh()
        rows, songs = store.comparisons(reviewer), store.tracks()
        for r in rows:
            r["tracks"] = dict(zip("ab", songs[r["comparison_id"]], strict=True))
        return {"comparisons": rows, "can_render": worker is not None}

    @api.post("/jobs")
    def add_job(sub: dict[str, Any] = body):
        a, b = sub.get("a"), sub.get("b")
        if not isinstance(a, str) or not isinstance(b, str) or a == b:
            raise HTTPException(422, "choose two different songs")
        if not known(a) or not known(b):
            raise HTTPException(404, "that song isn't in the listening room's library")
        if worker is None:
            raise HTTPException(409, "this engine can't render new pairs")
        job = store.add_job(a, b)
        worker.wake()
        return job

    @api.get("/jobs/{job_id}")
    def job(job_id: str):
        return answer(lambda: store.job(job_id))

    @api.post("/sessions")
    def open_session(sub: dict[str, Any] = body):
        who, cid = sub.get("reviewer"), sub.get("comparison_id")
        if not isinstance(who, str) or not isinstance(cid, str):
            raise HTTPException(422, "a review needs a listener and a comparison")
        test = who.startswith(TEST_PREFIX)
        return answer(lambda: store.open(cid, who, bool(sub.get("again")), synthetic=test))

    @api.get("/sessions/{session_id}")
    def session(session_id: str):
        return answer(lambda: store.session(session_id))

    @api.post("/sessions/{session_id}/events")
    def event(session_id: str, e: dict[str, Any] = body):
        return answer(lambda: store.event(session_id, e))

    @api.get("/media/{token}")
    def media(token: str):
        name = store.media(token)
        path = reviewset.clips_dir(lab_root) / name if name else None
        if path is None or not path.is_file():
            raise HTTPException(404, "this version can't be played")
        headers = {"Cache-Control": "private, no-store"}
        return FileResponse(path, media_type="audio/flac", headers=headers)

    @api.post("/duels/next")
    def next_duel(sub: dict[str, Any] = body):
        who = sub.get("reviewer")

        def look():
            with voting:
                duels.register(lab_root, who if isinstance(who, str) else "")
            return arena(who, sub=sub)

        return vote_answer(look)

    @api.post("/duels/votes")
    def duel_vote(sub: dict[str, Any] = body):
        def save():
            with voting:
                vote = duels.record(lab_root, sub)
            return arena(vote["who"], vote["duel_id"], sub)

        return vote_answer(save)

    @api.post("/duels/notes")
    def duel_note(sub: dict[str, Any] = body):
        def save():
            with voting:
                duels.write_note(lab_root, sub)
            return {"saved": True}

        return vote_answer(save)

    @api.get("/duel-media/{token}")
    def duel_media(token: str):
        name = duels.clip_for(lab_root, token)
        path = reviewset.clips_dir(lab_root) / name if name else None
        if path is None or not path.is_file():
            raise HTTPException(404, "this version can't be played")
        headers = {"Cache-Control": "private, no-store"}
        return FileResponse(path, media_type="audio/flac", headers=headers)

    @api.get("/results")
    def results():
        return review_export.analyze(review_export.reviews(store.records()))

    @api.post("/export")
    def export(sub: dict[str, Any] = body):
        name = datetime.now(UTC).strftime("%Y%m%d-%H%M%S-%f")
        out = lab_root / "exports" / name
        chosen = sub.get("set") if isinstance(sub.get("set"), str) else None
        review_export.export(store, out, chosen, sub.get("include_notes") is True)
        rows = review_export.load(out)
        return {
            "name": name,
            "folder": str(out),
            "reviews": len(rows),
            "eligible": sum(r["eligible"] for r in rows),
        }

    @api.get("/export/{name}")
    def export_zip(name: str):
        folder = lab_root / "exports" / name
        if not EXPORT_NAME.match(name) or not folder.is_dir():
            raise HTTPException(404, "no such export")
        buf = io.BytesIO()
        with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
            for p in sorted(folder.iterdir()):
                z.write(p, f"review-export-{name}/{p.name}")
        headers = {"Content-Disposition": f'attachment; filename="review-export-{name}.zip"'}
        return Response(buf.getvalue(), media_type="application/zip", headers=headers)

    app.include_router(api)
    return store
