# Repository structure: why it looks like this (2026-11-29)

Claude Opus 5.5, for the owner, before handing the repo to a second person. Decisions are in
`Decisions.md` (register, 29 Nov).

## Starting point

- **freereign before:** root `CLAUDE.md` was only a pointer to `agentsKnowledgeContextBase/!Catalog.md`.
  - `AGENTS.md` carried its own instructions, which had gone stale: "no backend or audio work", npm-only gates. Codex would have read these.
  - `AboutProject.md` had grown to 489 lines, and `ImplementationPlan.md` mixed finished and open work.
  - A `Prompts/` folder existed.
  - The "never commit" rule lived only in the owner's personal `~/.claude/CLAUDE.md`, so another person's Claude wouldn't see it.
- **ChessMayhem** (the owner's best-working repo) has these features:
  - **"The repository is the memory":** root `CLAUDE.md` is the agreement itself, with a table of memory files and what triggers an update to each, a session start and end checklist, and the rule that a chat decision goes into a file in the same turn.
  - **Records that can't be rewritten:** an append-only changelog, backlog rows that are never deleted, and immutable dated notes. Root documents win over notes.
  - **Owner-only decisions** in `Rulings.md`.
  - **Model tiers** sized by blast radius.
  - **One verify gate.**
  - **A "looks editable, isn't" list.**
  - **Hard-won rules:** no prompt, handoff or progress files. 49 such files from an earlier agent loop had to be archived.

## External guidance (what applied)

- **Claude Code memory docs:**
  - CLAUDE.md files from the working directory and its parents load at launch; subdirectory files load on demand.
  - Target under 200 lines per file.
  - `CLAUDE.local.md` is for personal instructions.
  - `.claude/rules/` with `paths` frontmatter allows path-scoped rules.
  - Claude reads AGENTS.md only when no CLAUDE.md exists.
  - https://code.claude.com/docs/en/memory
- **Claude Code large-codebases guide:**
  - Use a per-directory CLAUDE.md for each package, committed so teammates inherit it.
  - Shared hooks, deny rules and plugins go in `.claude/settings.json`; personal settings go in `settings.local.json`.
  - Add read deny rules for generated or vendored files.
  - https://code.claude.com/docs/en/large-codebases
- **Claude Code best practices:**
  - CLAUDE.md is advisory; hooks and deny rules are deterministic, so a rule that keeps needing emphasis belongs in a hook.
  - Give the agent a pass/fail check.
  - https://code.claude.com/docs/en/best-practices
- **AGENTS.md** (agents.md, Linux Foundation AAIF):
  - Use a small root file plus nested files for packages with their own commands; the nearest file wins.
  - Write concrete decisions, not generic advice.
  - https://agents.md/
- **AWS Kiro steering:** `product.md` / `tech.md` / `structure.md`, plus per-feature requirements, design and tasks. These map onto `AboutProjectContext.md`, the nested CLAUDE.md files and `Backlog.md`. https://kiro.dev/docs/steering/
- **Cline Memory Bank:** a project brief, active context and progress. Keep `progress` a summary, not a changelog. This is the same idea as `ProjectState.md`. https://docs.cline.bot/features/memory-bank.md
- **Anthropic, "Effective context engineering":** structured note-taking outside the context window is the agent's long-term memory. https://anthropic.com/engineering/effective-context-engineering-for-ai-agents
- **Team guides:**
  - Commit one shared file, keep personal layers gitignored, and review CLAUDE.md edits like code.
  - Five developers with five CLAUDE.md files drift apart.
  - CODEOWNERS plus branch protection makes ownership explicit.
  - Sources: https://medium.com/@binu_thayamkery/claude-code-on-a-team-whats-shared-what-s-private-and-how-not-to-step-on-each-other-11ebcea8d01c, https://dev.to/olivia_craft/your-team-has-5-claudemd-files-and-they-all-say-different-things-18gg, https://docs.github.com/enterprise-server@3.22/articles/about-code-owners/

## What freereign added beyond ChessMayhem

ChessMayhem has one owner and no data. freereign has two people, two machines, two stacks, and
data plus experiments outside git. So it adds:

- **Roles** in CLAUDE.md, a *Claimed by* column in the backlog, and "decided by" on every decision.
- **`Experiments.md`:** runs can't be compared without the commit, data version and config.
- **`Data.md`:** where every copy of the data lives and how to regenerate it.
- **Nested `web/CLAUDE.md` and `engine/CLAUDE.md`**, so the root stays under 200 lines.
- **A git-write hook in `.claude/settings.json`**, which turns the owner's personal never-commit rule into a repo rule both Claudes obey. Also read-deny rules on audio.

## Not verified

- **AGENTS.md:** Codex-specific limits (file count, size caps) come from third-party blogs.
- **Hooks on Windows:** behavior of `$CLAUDE_PROJECT_DIR` in hooks was checked against the docs only. The hook script itself was tested with sample inputs.
