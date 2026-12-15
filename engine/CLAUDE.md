# engine/ — Route DJ engine (Python)

Loaded when you work in `engine/`. Repo-wide rules (memory files, roles, git, done) are in the
root [CLAUDE.md](../CLAUDE.md); this file adds only what is specific to the engine. Setup and the
GPU-machine guide for humans are in [README.md](README.md).

## Stack and where it runs

Python 3.11 (`.python-version`), `uv` with a universal lockfile (Linux x86_64 + Windows).
Extras: `heavy` (demucs, whisperx), `light` (beat_this, librosa, pyloudnorm), `render`
(pedalboard, GPL-3.0, D5; scipy for the `eq` crossover), `api` (fastapi, uvicorn), `style`
(onnxruntime; Discogs-EffNet weights, CC BY-NC-SA, in `~/.cache/rdj/models`) plus exactly one of
`cu128` (NVIDIA) or `cpu`. Runs in **WSL2/Linux** (D9). Light commands (`ingest`, `handover`,
`merge`, tests) also work on Windows.

## Commands (run from `engine/`)

```
uv run pytest -q && uv run ruff check . && uv run ruff format --check .   # the gate
uv run rdj doctor            # machine check: python, codecs, paths, disk, GPU, packages
uv run rdj ingest            # manifest → library/<spotify_id>/track.json
uv run rdj status            # fresh counts per analyzer (--selection mvp|party|all)
uv run rdj analyze --benchmark | --limit N | --track ID | --only stems   # heavy tier
uv run rdj analyze --tier light --selection party   # beats, key, energy, structure (ENG-004)
uv run rdj analyze --tier style --selection party --device cpu   # style, mood, embedding (ENG-004b)
uv run rdj plan A [B] [--top N] [--json] [--planner rule-1|rule-2]   # plans A → B, or best next songs
uv run rdj labels --selection party        # OPM / mixed-language labels (ENG-025) + CSV report
uv run rdj mix A B [--segment] [--planner …]   # render a transition (ENG-006) → library/_mixes/
uv run python scripts/transition_eval.py --n 40 --device cuda   # render + critic, both planners
uv run python scripts/reel_metric.py       # trusted reel transitions → hit@10, cut error (ENG-009)
uv run rdj serve                           # engine API for the web app on 127.0.0.1:8765 (ENG-007)
uv run rdj arena build|board|gate|merge    # battle clips, leaderboard, gate, returned votes (ENG-026/027)
uv run rdj handover --dest DIR / uv run rdj merge --from DIR             # move data between machines
uv sync --extra heavy --extra light --extra cpu     # dev without a GPU (no CUDA wheels)
```

Paths: `--songs-root` / `RDJ_SONGS_ROOT` (default `<repo>/songs`), `--library-root` /
`RDJ_LIBRARY_ROOT` (default `<repo>/library`). For tests or experiments on this machine use a
separate library root, never the shared one.

## Invariants (break one and results silently go wrong)

1. **Track identity = Spotify track ID** (fallback `h_` + hash). The primary source is the first
   manifest file found on disk, resolved by ID3 `WOAS` tag when the name was sanitized.
2. **Every analysis result is stamped** `{analyzer, version, model, source_hash, params}` and is
   fresh only if all match *and* its artifacts exist. **Change an analyzer's output → bump its
   `version`.** Dependent analyzers carry what they consumed in `params` (lyrics' `vocals_from`).
3. **Writes are atomic** (temp + rename), artifacts first and JSON last, so an interrupted run
   never looks complete.
4. **`overrides.json` is never written by the engine** and always wins over computed values.
   The one exception is transport: `rdj merge` copies another machine's file to a track that has
   none. It never edits or overwrites an existing one, and reports a differing one instead.
   Keys read today: `lyrics_language`, `instrumental`, `bpm`, `key` (Camelot), `scene`
   (`opm`/`international`), `mixed_language`.
5. **Merge accepts a result only if its `source_hash` equals the local track's sha256.**
6. **One model on the GPU at a time**: the runner does one analyzer pass over all tracks, then
   tears down before the next.
7. **Heavy imports are lazy** (torch, demucs, whisperx), so light commands work without them.

## Adding an analyzer

Subclass `Analyzer` (`src/rdj/analyzers/base.py`): `name`, `version`, `stamp()`,
`blocked_reason()` for prerequisites, `setup/teardown` for models, `run()` returning a result with
`artifacts` relative to the track dir. Register it in `analyzers/__init__.py` (and a tier in
`TIERS`). Test it with a fake in the style of `tests/test_runner_and_handover.py`; for a real-audio
check, run a one-track library (see Experiments E1) and record the numbers in `Experiments.md`.

## File map

```
src/rdj/cli.py          argparse CLI (doctor, ingest, status, analyze, plan, labels, mix, serve, arena,
                        handover, merge)
src/rdj/config.py       roots, MVP playlists (D8), party playlists (Q4)
src/rdj/manifest.py     manifest → unique tracks; SourceResolver (ID3 WOAS fallback)
src/rdj/ingest.py       track.json records, hash cache, select_tracks
src/rdj/store.py        Library layout, atomic writes, Stamp, freshness
src/rdj/runner.py       resumable passes, run logs, benchmark sampling
src/rdj/analyzers/      base, stems (Demucs), lyrics (WhisperX on the vocal stem; official text
                        from a cached reference when it fits, Q7 b); light tier (ENG-004): beats
                        (beat_this), key (chroma on the instrumental stem), energy (LUFS, per-bar
                        levels), structure (novelty sections, 8-bar phrases); style (ENG-004b:
                        Discogs-EffNet ONNX → genre, top styles, moods, 1,280-d embedding)
src/rdj/rhythm.py       pure: BPM, meter, bar spans, per-bar levels, novelty, phrase grid
src/rdj/keys.py         pure: key from chroma (Krumhansl-Kessler), Camelot codes
src/rdj/plan.py         the plan schema (D6): CutPoint, Primitive, Plan, plan_id; timeline in beats
src/rdj/planner.py      TrackView from light results + overrides, route rules, exit/entry enumerator,
                        `plan_pair` / `next_tracks` (dispatch by version), the `rule-1` planner
src/rdj/rule2.py        planner `rule-2` (default, ENG-030/034): faults from what plays on both sides
                        (thin entry, vocal dropout, energy hole, tempo, level), moves cut, drop_mix,
                        echo_out, wash_out, brake, blend (bass swap), filter_fade
src/rdj/critic.py       automatic critic (ENG-033): faults measured on rendered audio (silence, dips,
                        level jump, bass dropout, beat break, trainwreck, clipping)
src/rdj/labels.py       OPM / mixed-language labels (ENG-025, Q12 c): computed, overrides win
src/rdj/render.py       segment renderer (ENG-006/034): splices at unity gain, loudness match, echo,
                        HPF/LPF sweeps, gain fades, low-band eq (bass swap), reverb, brake, stretch
                        ramps; overlaps (B before beat 0); `rdj mix`; cached in `library/_mixes/`
src/rdj/api.py          `rdj serve` (ENG-007): stateless FastAPI for `ApiMusicEngine`; arena sets and votes
src/rdj/arena.py        battle clips (30 s, exit at 12 s, -16 LUFS) and the vote store (ENG-026)
src/rdj/leaderboard.py  pure: Bradley-Terry board with bootstrap intervals, and the gate (ENG-027)
src/rdj/lyrics_text.py  pure text helpers: normalize, word alignment/WER, reference gate, line windows
src/rdj/audio.py        soundfile/soxr I/O, Opus writer (no ffmpeg needed)
src/rdj/handover.py     export to another machine, sha256-guarded merge
src/rdj/doctor.py       setup checks;  device.py: CUDA helpers
scripts/setup-wsl.sh    one-time setup on a GPU machine
scripts/heavy_watchdog.py  stdlib-only supervisor for long `rdj analyze` runs: restarts on a stall,
                        a failure streak or a crash; exit 75 = reset WSL (ENG-018)
scripts/language_survey.py  read-only per-window language survey for Q6 (E6)
scripts/lyrics_reference.py read-only WER against LRCLIB lyrics for Q7; `--offline` = cache only
scripts/transition_eval.py  render each sampled song's best next transition and run the critic
scripts/reel_metric.py   reel benchmark: trust filter (ENG-035), hit@10 and cut error (ENG-009)
scripts/reel_identify.py   reels as tracks in `<library>/_reels/`: prepare, analyze (stems + lyrics),
                        match (songs per reel → `_reels/_reports/reel-matches-<date>.*`)
tests/                  pytest; fake analyzers, no audio or GPU needed
```
