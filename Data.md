# Data — Route DJ

What data exists, where every copy lives, how big it is, and how to regenerate it. No audio,
stems, model weights or analysis results are ever committed; they are gitignored and move
between machines by drive or shared folder. Update this file whenever data is created, moved,
regenerated or deleted.

**Rights.** The library and reel audio are copyrighted recordings, for personal use only. Don't
upload them to public places or to services whose terms forbid it. Uploading to a private
Kaggle dataset was open question Q2, which the owner closed on 14 Dec: there is no Kaggle, and all
processing runs on the collaborator's laptop. Arena clips (D13) are renders of these recordings,
so who may hear them and how they travel is open question Q13.

## Inventory

| Dataset | Where (by machine) | Size | Produced by | Regenerate with |
| --- | --- | --- | --- | --- |
| `songs/` music library | owner: `freereign/songs/` (not in the owner's checkout on 14 Dec, and the collaborator's full copy below is the one that is processed) | 9.6 GB; 2,686 MP3 files, 2,384 unique tracks, ~152 h; 128 kbps / 48 kHz | spotDL from 7 Spotify playlists (Nov 2026); see `songs/README.md` | `spotify-library` skill (export → download → `build_manifest.py`) |
| `songs/manifest.csv` | with `songs/` | 2,688 rows | the original download session | don't edit; superseded by the rebuilt one if Q1 = replace |
| `songs/manifest.rebuilt.csv` | owner: `freereign/songs/` | 2,686 rows; all paths exist | `spotify-library/scripts/build_manifest.py` (29 Nov), from ID3 tags | the same script |
| `songs/` full copy (collaborator) | collaborator laptop: `D:\DJ\FreeReign\songs\` (Windows side) | 9.6 GB; 2,688 MP3 files, original `manifest.csv` (2,688 rows); all 1,428 MVP tracks resolve to audio, including the 2 listed below as missing | Google Drive export of the owner's "DJ Project" folder, 6 zips in `D:\DJ\`, extracted 29 Nov. The export's `Reels/` (141 mp4 + mp3, no `collection.json`) is left in `D:\DJ\_export\DJ Project\Reels\` | re-extract the zips |
| MVP handover set | owner → drive → collaborator: `~/freereign/songs/` in WSL | 1,426 files + manifest, 4.8 GB | `uv run rdj handover --dest <dir>` | the same command (skips files already there) |
| `reels/` reference reels | owner: `freereign/reels/` | 1.3 GB; 141 reels (mp4 + mp3), `collection.json`, `metadata.csv` | Instagram saved collection, 19 Nov 2026 | `instagram-saved` skill |
| `reels/collection.json`, `reels/metadata.csv` (reel inventories) | in git (owner, 14 Dec): `.gitignore` lets these two through, and the media in `reels/` stay ignored. They reach every clone with the owner's commit | 98 KB + 61 KB, text only | `instagram-saved` export, 19 Nov 2026. One entry per reel: link, creator, caption, the song Instagram lists, durations, play and like counts | `instagram-saved` skill, never by hand |
| `reels/MP3/` reel audio (collaborator) | collaborator WSL: `~/freereign/reels/MP3/` (141 mp3, 168 MB, copied 14 Dec from the Drive export's `Reels/MP3`). `collection.json` and `metadata.csv` arrive here with git (row above) | 168 MB | Drive export | copy again from `D:\DJ\_export\DJ Project\Reels\MP3` |
| `library/_reels/` reel analysis store | collaborator WSL: `~/freereign/library/_reels/` (one folder per reel code: `track.json`, stems, lyrics; `_runs/`, `_reports/reel-matches-<date>.*`) | ~7 MB per reel for stems | `engine/scripts/reel_identify.py` prepare / analyze / match (ENG-008) | the same script (resumable). Reports hold song names and times only, no lyric text |
| `library/` analysis store | owner: `freereign/library/` (not created yet); collaborator: `~/freereign/library/` | ~7.4 MB per track for stems + small JSON → ~10.5 GB for the MVP set | `rdj ingest` + `rdj analyze` (stamped results, D10) | `rdj analyze` (resumes; re-runs only stale results) |
| `library/<id>/overrides.json` (lyrics corrections) | collaborator: `~/freereign/library/` (58 tracks: 48 on 1 Dec, 10 on 2 Dec from the E6 survey; en 38, tl 13, es 3, instrumental 4); travel with `rdj merge` (ENG-022) | tiny | written by the collaborator with Claude (ENG-020/021). Keys `lyrics_language`, `instrumental`, `lyrics_note`, and (Q7 b) `lyrics_reference: false` to ignore a track's reference lyrics | not regenerable; they're human labels (D10). Never delete |
| `library/_lyrics_ref/lrclib/<track_id>.json` (reference lyrics) | collaborator: `~/freereign/library/_lyrics_ref/lrclib/` (1,424 files, 2 Dec: 1,419 found + 5 cached misses; the 50 E8 pilot ones first, the rest for the Q7 rollout, E10) | small text | `engine/scripts/lyrics_reference.py` (LRCLIB lookups; misses cached too) | the same script. **Copyrighted text: never commit, share or paste it**; reports carry numbers only. Lyrics stamps include it (Q7 b), so `rdj merge` carries these files where missing (never overwrites); deleting one makes that track's lyrics stale |
| `library/_reports/lyrics-reference-<date>.csv/.json` | collaborator: `~/freereign/library/_reports/` | small; numbers only | `engine/scripts/lyrics_reference.py` (E8 sample: `lyrics-reference-<date>`; E10 whole library: `lyrics-reference-all-<date>`) | the same script; `--offline` re-measures from the cache |
| `library/_reports/language-survey-<date>.csv/.json` | collaborator: `~/freereign/library/_reports/` | small | `engine/scripts/language_survey.py` (Q6 evidence) | the same script (~55 min on the RTX 4060) |
| Owner's WSL test env | owner WSL: `~/.venvs/rdj` (2.2 GB), `~/.cache/uv` (~2.6 GB), `~/rdjtest`, `~/rdjmini`, HF/torch caches | ~5 GB inside the WSL disk on C: | testing on 26 Nov | delete freely (INF-4) |
| Model weights | each machine: `~/.cache/torch`, `~/.cache/huggingface` | ~3–4 GB | downloaded on first `rdj analyze` | automatic |

## Known data issues

- **~8% of manifest paths don't match disk names** (spotDL sanitized `'` and similar). Ingest resolves them by ID3 tag, and the rebuilt manifest fixes them at the source.
- **2 MVP tracks have no audio:** "Sucker for Pain" and the "Link Up" Spider-Verse remix (failed downloads).
- **453 unique tracks are music-video rips** (`source = youtube`). They can have extra intros and outros; 109 differ from Spotify's length by more than 5 s.
- **Some files are edits of the song** (found by ear, 6 Dec, ENG-024): "Stayin' Alive" is a 1:32 edit (the real song is 4:45), and "Don't Stop Me Now - Remastered 2011" ends at 3:16, cut during the final "da da da" (the real song is 3:29). Spotify's listed length can match the edit, so the ±10 s reference match doesn't catch this.
- **Two stand-ins** (`source = stand-in`): "The Way We Were" (Rico J. Puno solo) and "Kumusta Ka Aking Mahal" (Tropavibes cover).

## Moving results between machines

Since 14 Dec all processing runs on the collaborator's laptop, and the results stay there.
Whether they come to the owner's laptop at all is Q13, and this copy is its option (c).

1. Owner: `uv run rdj handover --dest E:\rdj-handover` (from `engine/`; PowerShell works).
2. Collaborator: copy the folder into `~/freereign/songs/`, then follow `engine/README.md`.
3. Collaborator: copy `~/freereign/library/` to the drive when `rdj status` shows the passes done.
4. Owner: `uv run rdj ingest`, then `uv run rdj merge --from E:\library`. Merge accepts only results computed from byte-identical audio (sha256) and skips ones you already have.
