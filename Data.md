# Data — Route DJ

What data exists, where every copy lives, how big it is, and how to regenerate it. No audio,
stems, model weights or analysis results are ever committed; they are gitignored and move
between machines by drive or shared folder. Update this file whenever data is created, moved,
regenerated or deleted.

**Rights.** The library and reel audio are copyrighted recordings, for personal use only. Don't
upload them to public places or to services whose terms forbid it. Uploading to a private
Kaggle dataset is open question Q2.

## Inventory

| Dataset | Where (by machine) | Size | Produced by | Regenerate with |
| --- | --- | --- | --- | --- |
| `songs/` music library | owner: `freereign/songs/` | 9.6 GB; 2,686 MP3 files, 2,384 unique tracks, ~152 h; 128 kbps / 48 kHz | spotDL from 7 Spotify playlists (Nov 2026); see `songs/README.md` | `spotify-library` skill (export → download → `build_manifest.py`) |
| `songs/manifest.csv` | with `songs/` | 2,688 rows | the original download session | don't edit; superseded by the rebuilt one if Q1 = replace |
| `songs/manifest.rebuilt.csv` | owner: `freereign/songs/` | 2,686 rows; all paths exist | `spotify-library/scripts/build_manifest.py` (29 Nov), from ID3 tags | the same script |
| MVP handover set | owner → drive → collaborator: `~/freereign/songs/` in WSL | 1,426 files + manifest, 4.8 GB | `uv run rdj handover --dest <dir>` | the same command (skips files already there) |
| `reels/` reference reels | owner: `freereign/reels/` | 1.3 GB; 141 reels (mp4 + mp3), `collection.json`, `metadata.csv` | Instagram saved collection, 19 Nov 2026 | `instagram-saved` skill |
| `library/` analysis store | owner: `freereign/library/` (not created yet); collaborator: `~/freereign/library/` | ~7.4 MB per track for stems + small JSON → ~10.5 GB for the MVP set | `rdj ingest` + `rdj analyze` (stamped results, D10) | `rdj analyze` (resumes; re-runs only stale results) |
| Owner's WSL test env | owner WSL: `~/.venvs/rdj` (2.2 GB), `~/.cache/uv` (~2.6 GB), `~/rdjtest`, `~/rdjmini`, HF/torch caches | ~5 GB inside the WSL disk on C: | testing on 26 Nov | delete freely (INF-4) |
| Model weights | each machine: `~/.cache/torch`, `~/.cache/huggingface` | ~3–4 GB | downloaded on first `rdj analyze` | automatic |

## Known data issues

- **~8% of manifest paths don't match disk names** (spotDL sanitized `'` and similar). Ingest resolves them by ID3 tag, and the rebuilt manifest fixes them at the source.
- **2 MVP tracks have no audio:** "Sucker for Pain" and the "Link Up" Spider-Verse remix (failed downloads).
- **453 unique tracks are music-video rips** (`source = youtube`). They can have extra intros and outros; 109 differ from Spotify's length by more than 5 s.
- **Two stand-ins** (`source = stand-in`): "The Way We Were" (Rico J. Puno solo) and "Kumusta Ka Aking Mahal" (Tropavibes cover).

## Moving results between machines

1. Owner: `uv run rdj handover --dest E:\rdj-handover` (from `engine/`; PowerShell works).
2. Collaborator: copy the folder into `~/freereign/songs/`, then follow `engine/README.md`.
3. Collaborator: copy `~/freereign/library/` to the drive when `rdj status` shows the passes done.
4. Owner: `uv run rdj ingest`, then `uv run rdj merge --from E:\library`. Merge accepts only results computed from byte-identical audio (sha256) and skips ones you already have.
