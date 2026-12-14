# engine/ — Route DJ engine (Python)

Loaded when you work in `engine/`. Repo-wide rules (memory files, roles, git, done) are in the
root [CLAUDE.md](../CLAUDE.md); this file adds only what is specific to the engine. Setup and the
GPU-machine guide for humans are in [README.md](README.md).

## Stack and where it runs

Python 3.11 (`.python-version`), `uv` with a universal lockfile (Linux x86_64 + Windows).
Extras: `heavy` (demucs, whisperx) plus exactly one of `cu128` (NVIDIA) or `cpu`. Runs in
**WSL2/Linux** (D9). Light commands (`ingest`, `handover`, `merge`, tests) also work on Windows.

## Commands (run from `engine/`)

```
uv run pytest -q && uv run ruff check . && uv run ruff format --check .   # the gate
uv run rdj doctor            # machine check: python, codecs, paths, disk, GPU, packages
uv run rdj ingest            # manifest → library/<spotify_id>/track.json
uv run rdj status            # fresh stems/lyrics counts for the MVP set
uv run rdj analyze --benchmark | --limit N | --track ID | --only stems   # heavy tier
uv run rdj handover --dest DIR / uv run rdj merge --from DIR             # move data between machines
uv sync --extra heavy --extra cpu     # dev without a GPU (no CUDA wheels)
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
src/rdj/cli.py          argparse CLI (doctor, ingest, status, analyze, handover, merge)
src/rdj/config.py       roots, MVP playlists (D8)
src/rdj/manifest.py     manifest → unique tracks; SourceResolver (ID3 WOAS fallback)
src/rdj/ingest.py       track.json records, hash cache, select_tracks
src/rdj/store.py        Library layout, atomic writes, Stamp, freshness
src/rdj/runner.py       resumable passes, run logs, benchmark sampling
src/rdj/analyzers/      base, stems (Demucs), lyrics (WhisperX on the vocal stem; official text
                        from a cached reference when it fits, Q7 b)
src/rdj/lyrics_text.py  pure text helpers: normalize, word alignment/WER, reference gate, line windows
src/rdj/audio.py        soundfile/soxr I/O, Opus writer (no ffmpeg needed)
src/rdj/handover.py     export to another machine, sha256-guarded merge
src/rdj/doctor.py       setup checks;  device.py: CUDA helpers
scripts/setup-wsl.sh    one-time setup on a GPU machine
scripts/heavy_watchdog.py  stdlib-only supervisor for long `rdj analyze` runs: restarts on a stall,
                        a failure streak or a crash; exit 75 = reset WSL (ENG-018)
scripts/language_survey.py  read-only per-window language survey for Q6 (E6)
scripts/lyrics_reference.py read-only WER against LRCLIB lyrics for Q7; `--offline` = cache only
scripts/reel_identify.py   reels as tracks in `<library>/_reels/`: prepare, analyze (stems + lyrics),
                        match (songs per reel → `_reels/_reports/reel-matches-<date>.*`)
scripts/reel_identify.py   reels as tracks in `<library>/_reels/`: prepare, analyze (stems + lyrics),
                        match (songs per reel → `_reels/_reports/reel-matches-<date>.*`)
tests/                  pytest; fake analyzers, no audio or GPU needed
```
