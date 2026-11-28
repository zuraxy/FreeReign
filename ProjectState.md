# Project state — Route DJ

What is implemented and where it runs. **Last updated: 2026-11-29.** History is in
[CHANGELOG.md](CHANGELOG.md); open work in [Backlog.md](Backlog.md); data locations in
[Data.md](Data.md); run results in [Experiments.md](Experiments.md). Update this file whenever a
feature lands, a gate count changes or a run finishes.

## Where it stands

| | |
| --- | --- |
| Phase | Engine phase. The UI prototype is done (mock data); the engine's heavy tier is built and waiting for its first GPU run |
| Code | `main` at `357863b` ("planning phase done"). **Uncommitted:** `engine/`, the move of the UI into `web/`, the repository restructure (29 Nov) |
| Next | Collaborator: GPU benchmark, then full heavy run (ENG-010). Owner side: light tier (ENG-004), then the M1 tracer bullet |
| Quality | `web`: `npm run verify` green (29 Nov; 15 tests). `engine`: 11 tests, ruff clean (26 Nov). **Engine not yet run on an NVIDIA GPU** |

## Architecture

```
web/ (Next.js UI) → Route DJ app state (reducer/selectors) → MusicEngine contract
                                                            → MockMusicEngine (today)
                                                            → ApiMusicEngine → FastAPI in engine/ (planned, ENG-007)
engine/ (Python, WSL2): manifest → ingest → library/ store → analyzers (stamped) → planner → renderer (planned)
```

Decisions behind it: [Decisions.md](Decisions.md) D1–D12.

## Implemented

**Web UI (`web/`, July 2026).** Next.js 16 App Router, strict TypeScript, Tailwind, Framer Motion.
- **Layout:** desktop compass with route strip, current track and candidate cards A–H, axes, routing guide, wildcard, player bar. Mobile gets a scroll-snap candidate rail.
- **State:** a typed `MusicEngine` contract, a deterministic `MockMusicEngine`, and a pure reducer with selectors.
- **Interactions:** selection and queueing, Add Next search, simulated playback, route advancement, export, keyboard help, plus loading, empty, failure and preparation states.
- **Not real yet:** 18 fictional tracks and simulated playback. No audio is played and no real recommendation is made.

**Engine (`engine/`, 26 Nov).** Python 3.11, `uv`, runs in WSL2. CLI `rdj`:
- **`ingest`:** `songs/manifest.csv` → `library/<spotify_id>/track.json`. It dedupes, picks a primary file and hashes it with sha256. It resolves sanitized file names through the ID3 `WOAS` Spotify tag.
- **`analyze`** (heavy tier):
  - Demucs stems (vocals + instrumental, ~124 kbps Opus), then WhisperX word-timestamped lyrics on the vocal stem.
  - Runs as sequential passes and is resumable.
  - Each result is stamped, a failing track doesn't stop the batch, runs are logged, and `--benchmark` projects the total time.
- **`handover` / `merge`:** move audio to the GPU machine and bring results back, with a sha256 check.
- **`doctor`, `status`.** Plus `engine/scripts/setup-wsl.sh` and a GPU-machine guide in `engine/README.md`.

## Not started

- Light-tier analyzers (beats, key, structure, energy, embeddings), the SQLite index, the planner, the renderer, the API, the reel benchmark, feedback capture, mashups, and the ranker. See [Backlog.md](Backlog.md).
- A frontend usability study, automated accessibility checks, visual regression tests.

## Known limitations

- **Web:**
  - Playback is simulated.
  - The overlay doesn't fully trap focus.
  - Next.js pulls in vulnerable transitive PostCSS and Sharp releases, with no non-breaking fix available.
- **Engine:**
  - The lyrics alignment model is English-centric. Tagalog falls back to segment-level timing, which is why OPM is phase 2.
  - Music-video rips (453 unique tracks) can have extra intros and outros.
  - 2 MVP tracks have no audio (failed downloads).
- **Data:** `songs/manifest.csv` lists un-sanitized names for ~8% of rows. Ingest copes; a corrected `songs/manifest.rebuilt.csv` exists (open question Q1).
