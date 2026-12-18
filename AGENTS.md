# AGENTS.md — Route DJ

**Read [CLAUDE.md](CLAUDE.md).** It is the single working agreement for every agent in this
repository, whichever model or vendor. This entry point makes the shared project-memory
workflow explicit for tools that discover `AGENTS.md`; it does not create separate memory.

In short:

- The repository is the memory. Read `CLAUDE.md`, then `ProjectState.md`, then the item you are
  taking from `Backlog.md`. Before you finish, update the backlog, `CHANGELOG.md` and any memory
  file whose facts changed.
- Decisions are made by people and recorded in `Decisions.md`. Never infer one from the code.
- Never commit, push, merge or rebase; the humans make every commit.

## Project memory checklist

1. Start with `CLAUDE.md`, `ProjectState.md` and the relevant `Backlog.md` item. Read
   `AboutProjectContext.md` when new to the project, `Decisions.md` before proposing design,
   and `Data.md` before touching data. Load the relevant stack's `CLAUDE.md` for stack work.
2. Claim the work in `Backlog.md`. Use repository evidence for current capabilities; distinguish
   implemented behavior, historical results, research findings and proposals.
3. Before finishing, update the backlog and prepend a dated `CHANGELOG.md` entry. Update
   other memory files only when their facts change. Preserve earlier records and notes.
4. For DJ-domain work, consult
   [the DJ technique handbook](notes/research/2026-12-15-dj-technique-handbook.md).
   It is sourced research, not an architecture decision or proof of audible quality.
   Check the actual musical window, distinguish a downbeat from a phrase boundary, and label
   suggested thresholds and unimplemented capabilities honestly.

Memory is shared across agents and vendors. Do not rely on private agent memory or chat history
as the sole record of a project fact. The complete rules and conflict precedence remain in
`CLAUDE.md` and `Decisions.md`.
