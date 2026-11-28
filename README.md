# Route DJ (freereign)

An AI-assisted DJ for a personal music library: steer a continuous session on a compass of
next-track options while the system plans and renders the transitions (wordplay cuts, blends,
eventually mashups). See [AboutProjectContext.md](AboutProjectContext.md).

| Folder | What | Start here |
| --- | --- | --- |
| [`web/`](web/) | Next.js UI prototype (compass, route strip, player), mock engine | [web/README.md](web/README.md) |
| [`engine/`](engine/) | Python engine: ingest, analysis store, Demucs stems + WhisperX lyrics, handover/merge | [engine/README.md](engine/README.md) |
| [`notes/`](notes/) | Research, audits, experiment write-ups, archive | [notes/README.md](notes/README.md) |

**Working here (people and agents):** read [CLAUDE.md](CLAUDE.md) first. The repository is the
memory: [ProjectState.md](ProjectState.md) (what works now), [Backlog.md](Backlog.md) (what's
next), [Decisions.md](Decisions.md) (what's decided), [CHANGELOG.md](CHANGELOG.md),
[Experiments.md](Experiments.md), [Data.md](Data.md).

Audio (`songs/`, `reels/`) and analysis results (`library/`) are never committed. They are
copyrighted recordings for personal use; see [Data.md](Data.md).
