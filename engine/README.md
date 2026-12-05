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
| `rdj status` | How many selected tracks have fresh stems and lyrics |
| `rdj analyze` | Runs the heavy tier. Flags: `--benchmark [N]`, `--limit N`, `--track ID`, `--only stems`, `--selection all`, `--device cpu`, `--force`, `--demucs-model`, `--stems 4`, `--whisper-model`, `--batch-size`, `--language` |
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
uv sync --extra heavy --extra cpu   # CPU-only build for development without a GPU
uv run pytest
uv run ruff check .
```
