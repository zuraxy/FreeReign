# Route DJ engine

Python side of Route DJ: track ingest, the analysis store, and analyzers. Architecture decisions
live in [`../Decisions.md`](../Decisions.md); agent rules in [`CLAUDE.md`](CLAUDE.md) and [`../CLAUDE.md`](../CLAUDE.md).

**What works today:** the heavy tier, meaning Demucs stems and WhisperX word-timestamped lyrics.
It's built to run as a long batch on a machine with an NVIDIA GPU. The light tier (beats, key,
structure, embeddings), the planner, and the renderer come next.

Audio never goes into git. It moves between machines on a drive or shared folder (see "Handover").

---

## Running the heavy tier (GPU machine)

Tested target: Windows 11 + WSL2 Ubuntu + NVIDIA RTX (8 GB VRAM is enough).

### 1. One-time machine setup (Windows side)

1. Update the **NVIDIA driver on Windows** (GeForce Experience / NVIDIA app, or nvidia.com).
   Don't install a driver inside Ubuntu, because WSL uses the Windows one.
2. Install WSL2 Ubuntu if it isn't there yet. In PowerShell:
   ```powershell
   wsl --install -d Ubuntu
   ```
   Reboot if asked, then open **Ubuntu** from the Start menu and create a user.
3. In Ubuntu, confirm the GPU is visible:
   ```bash
   nvidia-smi
   ```

### 2. Get the code and the audio (inside Ubuntu)

Keep everything inside the Ubuntu home folder, not under `/mnt/c`, because file access there is
several times faster.

```bash
cd ~
git clone https://github.com/zuraxy/freereign.git
mkdir -p ~/freereign/songs
```

Copy the **handover folder** you were given (it has `manifest.csv` plus playlist folders of MP3s)
into `~/freereign/songs/`. From Windows Explorer the Ubuntu home folder is at
`\\wsl$\Ubuntu\home\<your-ubuntu-user>\freereign\songs`. You should end up with
`~/freereign/songs/manifest.csv`.

### 3. Install (one time, ~10-20 min, ~5 GB download)

```bash
cd ~/freereign
bash engine/scripts/setup-wsl.sh
```

It ends with `rdj doctor`, which should show the GPU and no `FAIL` lines.

The script installs `uv` into `~/.local/bin`, but your open terminal doesn't know about it yet.
Run `source ~/.local/bin/env`, or close and reopen Ubuntu, before the next step. Otherwise you
get `uv: command not found`.

### 4. Run

```bash
cd ~/freereign/engine
uv run rdj ingest                 # registers tracks (~1 min)
uv run rdj analyze --benchmark    # 10 tracks: per-track time, GPU memory, projected total
uv run rdj analyze                # the full run (overnight)
```

- The full run makes **two passes**: stems for every track, then lyrics for every track. Only one
  model is in GPU memory at a time.
- **Safe to stop** with Ctrl+C, a sleeping laptop, or a reboot. Run `uv run rdj analyze` again
  and it skips finished tracks.
- Check progress any time with `uv run rdj status`.
- A failing track is logged and skipped. Logs are in `~/freereign/library/_runs/`.
- First run downloads the models (~3 GB) into `~/.cache`.

**For the overnight run, start it under the watchdog.** On 29 Nov a Windows NVIDIA driver reset
froze a run with no error: the GPU sat at 0% while the process waited forever. The watchdog
restarts the run when no track finishes for 10 minutes, when 5 tracks fail in a row, or when it
crashes. Finished tracks are kept. Launch it from **Windows PowerShell**, so it can also reset WSL
if the GPU connection is lost:

```powershell
for ($i = 0; $i -lt 3; $i++) { wsl -d Ubuntu -- bash -lc "python3 ~/freereign/engine/scripts/heavy_watchdog.py"; if ($LASTEXITCODE -ne 75) { break }; wsl --shutdown; Start-Sleep 20 }
```

Or, inside Ubuntu, `python3 ~/freereign/engine/scripts/heavy_watchdog.py`. That restarts the run,
but if the GPU is lost it stops and asks you to run `wsl --shutdown`. Pass `rdj analyze` options
after `--`, e.g. `... heavy_watchdog.py -- --demucs-model htdemucs`. Keep the window open, since
closing it stops the run.

Close games and browsers during the run (16 GB of RAM is tight). If you see "CUDA out of memory"
during lyrics, rerun with `uv run rdj analyze --batch-size 4`.

Faster, lower-quality stems: `--demucs-model htdemucs` (~4x faster than the default
`htdemucs_ft`). Use the benchmark numbers to decide, and stick to one choice for the whole run,
since changing it later re-runs every track.

### Light tier: beats, key, energy, structure (ENG-004)

Run it after the heavy tier: `key` and `energy` read the stems when a track has them.

```bash
uv sync --extra heavy --extra light --extra cu128      # once, adds beat_this, librosa, pyloudnorm
uv run rdj analyze --tier light --selection party      # 1,111 party tracks, ~2-3 h (E14)
uv run rdj status --selection party
```

Four passes, ~8 s per track in all on the RTX 4060: `beats` (beat_this on the GPU, ~1 s; the
first run downloads its 77 MB checkpoint), then `key`, `energy` and `structure` on the CPU. Same
resume and logging behavior as the heavy tier. `--selection party` is both Bar/Club Party lists
(Q4); `mvp` still includes Night Drive.

### Planning transitions: the rule planner (ENG-005)

Needs the light tier. Plans are computed on demand and never stored.

```bash
uv run rdj plan "Calle Ocho" 0OPyDgTRuIdCJ9B4bYSths      # plans from song A to song B, best first
uv run rdj plan "Daft Punk - One More Time" --top 10     # the best next songs in the party set
uv run rdj plan A B --direction up --json                # energy direction; full plans as JSON
uv run rdj labels --selection party                      # OPM / mixed-language labels + a CSV
```

A song is its Spotify ID or any unique text from "artists - title". The planner enumerates
`cut` and `echo_out` at phrase and section starts (A after its first quarter, B in its first
60%), scores tempo (half and double time count as the same), key (Camelot, discounted when the
key is unsure), phrase alignment, vocals running through the cut, energy and placement, and
writes a "why" from the scores. Pairs that join an OPM and a non-OPM song get no plans (owner
rule, 6 Dec). Fix a wrong label or analysis value in the track's `overrides.json`: `"scene":
"opm"`, `"mixed_language": true`, `"bpm": 128`, `"key": "8A"`.

### Style, the critic and the reel benchmark (ENG-004b, ENG-033, ENG-009)

The `style` extra (onnxruntime, in `scripts/setup-wsl.sh`) runs Discogs-EffNet on the CPU. Its
model files are not in the repository (CC BY-NC-SA 4.0, personal use): put the EffNet and five
heads (`discogs-effnet-bsdynamic-1`, `danceability`, `mood_party|relaxed|sad|happy|aggressive`
`-discogs-effnet-1`, each `.onnx` + `.json`) from https://essentia.upf.edu/models in
`~/.cache/rdj/models/discogs-effnet/` (or `RDJ_MODELS_DIR`). Without them the pass says what is
missing.

```bash
uv run rdj analyze --tier style --selection party --device cpu   # ~1.5 s a song
uv run python scripts/transition_eval.py --n 40 --device cuda    # render + critic, both planners
uv run python scripts/reel_metric.py                             # trusted reel transitions → hit@10, cut error
```

### Rendering, the app and the arena (ENG-006, ENG-007, ENG-026, ENG-027)

Needs the `render` extra (pedalboard), and `api` (FastAPI, uvicorn) for `rdj serve`; both are in
`scripts/setup-wsl.sh`.

```bash
uv run rdj mix "Calle Ocho" 0OPyDgTRuIdCJ9B4bYSths       # preview WAV in library/_mixes/: 15 s of A, the transition, 15 s of B
uv run rdj mix A B --move cut --segment                   # only the rendered segment
uv run rdj serve                                          # the engine API on http://127.0.0.1:8765 for the web app
uv run rdj arena build --battles 12 --seed 1              # a set of battle clips in library/_arena/sets/<id>/
uv run rdj arena board --by move                          # the leaderboard from the votes so far
uv run rdj arena gate rule-2 rule-1                       # the arena half of the gate (exit 0 = passes)
uv run rdj arena merge votes-from-a-listener.jsonl        # add returned votes (no duplicates)
```

The web app uses the engine when started with `NEXT_PUBLIC_RDJ_ENGINE=api` (in `web/.env.local`,
gitignored), with `rdj serve` running in WSL; WSL forwards localhost, so the browser on Windows
reaches it. The API listens on 127.0.0.1 only and allows only the local web app's origin, since
it serves the audio. Renders and clips are of copyrighted songs: they stay in the private library.

### Troubleshooting

| Symptom | Fix |
|---|---|
| Process gets "Killed" | WSL only gets half the PC's RAM by default. In Windows, create `%UserProfile%\.wslconfig` with `[wsl2]` and `memory=12GB` on the next line, run `wsl --shutdown`, and reopen Ubuntu |
| `CUDA out of memory` | `uv run rdj analyze --batch-size 4` (lyrics), or close other GPU apps |
| `Unable to load libcudnn...` | `uv sync --extra heavy --extra cu128` again, then rerun. Send `library/_runs/` logs if it persists |
| `nvidia-smi` not found in Ubuntu | Update the Windows NVIDIA driver, then `wsl --shutdown` |
| `uv: command not found` right after setup | `source ~/.local/bin/env`, or reopen Ubuntu |
| No new track for many minutes, GPU at 0%, Python busy on the CPU | The Windows GPU driver reset (Event Viewer: `nvlddmkm` event 153). Kill the run (`kill -9 <pid>`), run `wsl --shutdown` in PowerShell, and start again, or let the watchdog do it |

### 5. Send the results back

Copy `~/freereign/library/` (Explorer: `\\wsl$\Ubuntu\home\<user>\freereign\library`) to the
drive. That's about 7.4 MB per track, so ~10.5 GB for the 1,426 MVP tracks.

---

## Handover and merge (main machine)

From `engine/` on the machine that has the full `songs/` library (Windows PowerShell works for
these two commands; no GPU packages needed):

```powershell
uv run rdj handover --dest E:\rdj-handover        # manifest + 1,426 MVP tracks (~4.8 GB)
```

When the results come back:

```powershell
uv run rdj ingest
uv run rdj merge --from E:\library
```

Merge only accepts a result if it was computed from byte-identical audio (sha256 check), and it
skips results you already have.

---

## Commands

| Command | What it does |
|---|---|
| `rdj doctor [--light]` | Checks Python, audio codecs, paths, disk, GPU, and heavy packages |
| `rdj ingest` | `manifest.csv` → `library/<spotify_id>/track.json` (dedupe, primary file, sha256, MVP flag) |
| `rdj status` | How many selected tracks have fresh results, per analyzer (`--selection mvp\|party\|all`) |
| `rdj analyze` | Runs the heavy tier, or the light one with `--tier light`. Flags: `--benchmark [N]`, `--limit N`, `--track ID`, `--only stems`, `--selection party\|all`, `--device cpu`, `--force`, `--demucs-model`, `--stems 4`, `--whisper-model`, `--batch-size`, `--language` |
| `rdj plan A [B]` | Transition plans from A to B, or A's best next songs (`--top`, `--direction hold\|up\|down`, `--selection`, `--json`) |
| `rdj labels` | OPM / mixed-language route labels per track and a CSV in `library/_reports/` |
| `rdj mix A B` | Renders a transition to a preview WAV (`--move`, `--plan`, `--rank`, `--direction`, `--context`, `--segment`) |
| `rdj serve` | The engine API for the web app (`--host`, `--port`, `--selection`, `--origin`) |
| `rdj arena build\|board\|gate\|merge` | Battle sets, the leaderboard, the gate, and merging returned votes |
| `rdj handover --dest DIR` | Copies the manifest + selected audio for another machine |
| `rdj merge --from DIR` | Imports another machine's analysis results |

Global flags: `--songs-root` (env `RDJ_SONGS_ROOT`, default `<repo>/songs`) and `--library-root`
(env `RDJ_LIBRARY_ROOT`, default `<repo>/library`).

## Store layout

```
library/<spotify_track_id>/
  track.json               identity, playlists, MVP flag, primary source path + sha256
  analysis/stems.json      stamp + artifacts + per-stem loudness
  analysis/lyrics.json     stamp + language + segments with word timestamps
  analysis/beats.json      beat + downbeat times, BPM, beats per bar (light tier)
  analysis/key.json        key, Camelot code, confidence, top 3, mean chroma
  analysis/energy.json     LUFS, peak, per-bar levels: mix, low end, vocals, instrumental
  analysis/structure.json  section boundaries and 8-bar phrase starts (bars from first downbeat)
  stems/vocals.opus        48 kHz Ogg Opus
  stems/instrumental.opus
  overrides.json           manual corrections (never written by the engine)
library/_runs/*.jsonl      per-track run logs
```

Each analysis JSON has a `stamp` (`analyzer`, `version`, `model`, `source_hash`, `params`). A
result counts as done only if the stamp matches what the current code would produce and its
files exist. Changing a model or setting makes only the affected results stale. Lyrics also go
stale when the vocal stem they came from changes.

## Development

```bash
uv sync --extra heavy --extra light --extra cpu   # CPU-only build for development without a GPU
uv run pytest
uv run ruff check .
```
