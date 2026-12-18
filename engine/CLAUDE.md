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
# Local listening experiments (ENG-040–047, WEB-12). They need an experiment root: --lab / RDJ_LAB_ROOT
uv run rdj review prepare|build|verify     # snapshot the library, render a set of three versions, check it
uv run rdj replay --audio 07,13,16         # the archived plans and previews still come out the same
uv run rdj learn fit --source review|arena --target acceptance|preference|favorites --shadow
uv run rdj learn evaluate --cohort discovery --shadow     # held-out scores and advice; exit 3 = too few answers
uv run rdj learn sample --cohort discovery --count 24 --seed N   # render the next blind duels
uv run rdj learn pack --listener NAME --out DIR           # their open duels as files for a private page
uv run rdj learn receive answers.json                     # add the answers that came back
uv run rdj learn feedback --set NAME [--set NAME2] --listener NAME --out DIR [--name FILE.md]   # answers, notes and clips for a reviewer
uv run rdj learn focus --count 24 --seed N                # duels of the best versions on songs that fit
uv run rdj learn focus --ask moment --count 24 --seed N   # the reel DJ's cut point against rule-3's own
uv run rdj learn release report|power|build               # fails closed, on hold until Q17/Q18
# The v4 study (ENG-057–061): its sets are built and analyzed by name, and asked before older ones
uv run rdj learn v4 preflight --study DIR                 # freeze the song families, count what is left
uv run rdj learn v4 build --study DIR --round 1 --name v4-r01 --count 24 --seed N   # round 2 (next song) once round 1 is answered; 3+ not yet
uv run rdj learn v4 amend --study DIR --name v4-r01 --seed N   # redraw pairs nobody could hear, only before anyone has the set
uv run rdj learn v4 verify|index|analyze|report --study DIR --name v4-r01   # analyze, report: exit 3 = too few answers
uv run rdj learn v4 heard --study DIR --name v4-r01 --listener NAME --by WHO --said "…"   # count answers on a listener's word
uv run rdj learn v4 next --song ID --direction hold|up|down --playhead S    # try the next-song selector
uv run rdj learn pack --set v4-r01 --listener NAME --out DIR                # one set; without --set, all they still have open
uv run python scripts/handover_fixtures.py --lab DIR --songs-root DIR       # rule-3 and rule-4 on known complaints
uv run python scripts/planner_eval.py --lab DIR --songs-root DIR --pairs 40   # rule-3 against rule-2 (--planners A,B)
uv run python scripts/window_recall.py --lab DIR --songs-root DIR [--planner rule-4]   # reel moments it can reach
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
8. **Experiments write to the experiment root, never to `library/`** (`lab.py`): runs, sets and
   duels are immutable, the review database and the vote file only grow.
9. **Kinds of evidence don't mix** (`evidence.py`): three-way marks, two-version duels, critic
   scores and release votes are separate. A critic score is never a label, `test-…` listeners never
   count, and a learned model only advises (`--shadow`) until a release decision.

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
src/rdj/lab.py          the experiment root: library snapshot, stems on demand, immutable runs
src/rdj/replay.py       replays archived plans and previews, checks IDs and samples (`rdj replay`)
src/rdj/events.py       measured beats, attacks, vocal phrases and low end of a track
src/rdj/cues.py         pairs of moments for a handover, with whole vocal pickups
src/rdj/rule3.py        planner `rule-3` (experimental, not the default): windows, 2–16 bars of
                        preparation, bass, voice and rhythm handed over at their own times
src/rdj/rule4.py        planner `rule-4` (experimental, v4): rule-3's clock and checks with its own
                        shortlist, scores and handovers; no fallback to an older planner
src/rdj/musical_handover.py  what is heard in a handover: the preparation and release policy, its
                        events and windows, and the proof that only one deck changed
src/rdj/next_song.py    next song first, transition second (ENG-059): pool, 40 candidates, fit,
                        three rendered, or wait for A's next phrase; offline prototype
src/rdj/mixplan.py      its plan schema 2, with legality checks; schema 1 (`plan.py`) is unchanged
src/rdj/mixrender.py    its renderer; buses.py: aligned stems, or the full mix when they don't fit
src/rdj/diagnostics.py  faults on rendered audio (beats, lines, voices, low end); hand-set prices.
                        Critic v3 stays as it is
src/rdj/mixsearch.py    renders the finalists of rule-3 or rule-4 (`POLICIES`), repairs or rejects them, picks one
src/rdj/contrasts.py    one declared change to a transition; reviewset.py: matched blind clips
src/rdj/reviewdb.py     reviews in SQLite: every action is an event; review_export.py: export, counts
src/rdj/review_api.py   `/api/review`: loopback only; review_cli.py: `rdj review`, `rdj replay`
src/rdj/evidence.py     answers → labeled rows, song families, partitions
src/rdj/preference.py   small shadow models with held-out checks, or what evidence is missing
src/rdj/duels.py        blind two-version duels, their votes, and the result shown after a vote
src/rdj/cards.py        for the arena page: covers from the MP3s, waveforms, a plan in words
src/rdj/listening_pack.py  one invited person's duels as a folder that opens from disk, and their answers back
src/rdj/focus.py        a set of best versions on reel pairs or close songs, nothing asked twice
src/rdj/feedback.py     one listener's answers, notes and clips as a folder with an index, others' beside them
src/rdj/duel_sampler.py which duels to ask next (contextual dueling bandit), all odds logged
src/rdj/cohorts.py      one frozen family map for the whole library, and which families were already used
src/rdj/rounds.py       v4 rounds: controlled pairs, their proofs and checks, and what the answers say
src/rdj/song_rounds.py  v4 round 2: each selector's first next song from one pool, both by rule-3
src/rdj/release.py      the fail-closed release report; learn_cli.py: `rdj learn`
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
scripts/window_recall.py   which reel moments each planner reaches, per search stage (ENG-040)
scripts/planner_eval.py    two planners on untouched songs, rendered and measured
scripts/handover_fixtures.py  both planners on six pairs listeners complained about, with clips
scripts/reel_identify.py   reels as tracks in `<library>/_reels/`: prepare, analyze (stems + lyrics),
                        match (songs per reel → `_reels/_reports/reel-matches-<date>.*`)
tests/                  pytest; fake analyzers, no audio or GPU needed
```
