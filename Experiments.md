# Experiments — Route DJ

Every benchmark, analysis or training run whose numbers someone might quote later. One row per
run, newest last. Longer write-ups go in `notes/experiments/YYYY-MM-DD-topic.md`, linked from
the row. Runs can't be compared without the commit, data version and config, so always record
them.

**Rules.** Never edit a past row's numbers. If a run was wrong, add a row that says so. Record
failed and aborted runs too; they are information.

| ID | Date | Who / machine | Commit + data | What ran (config) | Result | Verdict |
| --- | --- | --- | --- | --- | --- | --- |
| E1 | 2026-11-26 | owner + Claude / owner's laptop (Core 7 150U, CPU only, WSL2) | uncommitted engine; 1 track (Stayin' Alive, 93 s, sanitized file name) | `rdj analyze --device cpu --demucs-model htdemucs --whisper-model small` | Stems 89 s (first load 45 s), lyrics 221 s (load 158 s); language `en`; 113/113 words aligned; rerun skips both passes | Pipeline correct end to end on CPU. Not a speed reference; the GPU numbers come from E3 |
| E2 | 2026-11-26 | same | E1's vocal stem | Opus `compression_level` sweep via libsndfile 1.2.2 | 0.4 → 314 kbps, 0.6 → 214, 0.7 → 164, 0.78 → ~124, 0.8 → 114, 0.9 → 63 | Chose 0.78 (~7.4 MB per track for 2 stems); sources are 128 kbps MP3 |
| E3 | — | collaborator / RTX 4060 8 GB laptop | — | `rdj analyze --benchmark` (10 tracks, defaults: `htdemucs_ft`, `large-v3`) | pending | Decides Q3 (Demucs model) and the full-run schedule |
