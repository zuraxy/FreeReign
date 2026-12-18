# web/ — Route DJ UI

Loaded when you work in `web/`. Repo-wide rules (memory files, roles, git, done) are in the root
[CLAUDE.md](../CLAUDE.md); this file adds only what is specific to the UI.

## Stack

Next.js 16 App Router, React 19, strict TypeScript 6.0.3, Tailwind 4, Framer Motion, Lucide,
Vitest + React Testing Library (jsdom). TypeScript 6.0.3 and ESLint 9.x are **pinned** because
newer majors break the Next.js lint stack; don't upgrade them casually.

## Commands (run from `web/`)

```
npm run dev        # http://localhost:3000 (also the "web" config in .claude/launch.json)
npm run verify     # lint + typecheck + vitest + next build — the gate
npm run test       # vitest only
npm run build:pack -- --outDir DIR   # the Arena as one index.html, next to the files of `rdj learn pack`
npm run format     # prettier (write); only on files you changed
```

With the real engine: run `rdj serve` in WSL, put `NEXT_PUBLIC_RDJ_ENGINE=api` in `web/.env.local`
(gitignored), then `npm run dev`. Without the flag the app uses the mock. `/review` always talks to
the real engine. `/review` asks about everything the listener still has open, in one run;
`/review?set=v4-r01` about that set only.

## Architecture rule

```
components/route-dj/*  →  RouteDJApp (controller)  →  lib/route-dj (pure reducer, selectors, positioning)
                                                   →  lib/music-engine/MusicEngine.ts (contract)
                                                        → MockMusicEngine.ts (today, deterministic, fixtures in data/)
                                                        → ApiMusicEngine.ts (ENG-007: `rdj serve`, real audio;
                                                          NEXT_PUBLIC_RDJ_ENGINE=api, see createMusicEngine.ts)
```

- **Visual components never import `data/` fixtures or an engine implementation.** They get
  everything through the controller and selectors.
- **Reducer transitions stay pure** and are tested directly (`tests/reducer.test.ts`).
- **The `MusicEngine` contract is shared with the engine's future API.** Changing a method or
  type in `lib/music-engine/types.ts` is `[O]` work: update the mock, the tests, and note it in
  `Decisions.md` if it changes what the backend must provide.
- **Async engine calls can overlap** (WEB-4, handled): route commands go through `commandQueue`
  one at a time, ticks and user seeks through a second queue, and a route epoch drops results
  that come back after the route changed. Keep new engine calls inside those queues.
- **The listening room (`/review`, WEB-12) is separate from the route.** It talks only to
  `ReviewClient` (`lib/review/types.ts`), never to `MusicEngine`. Nothing that tells versions apart
  may reach the screen before an answer is in (no vote share, technique or length). ✗ ✓ ♡ are independent: never clear one for another.
  Every action goes through `outbox.ts`, which keeps it until the engine has it.
- Magic numbers (delays, positions) live in `lib/route-dj/constants.ts` and `positioning.ts`.

## File map

```
app/                      layout, page, globals.css (design tokens as CSS variables)
components/route-dj/      RouteDJApp (controller), RecommendationCanvas (compass), cards, PlayerBar,
                          RouteTimeline (route strip), AddNextPanel, KeyboardHelp, StatusToast
lib/music-engine/         MusicEngine contract, types, MockMusicEngine, ApiMusicEngine, createMusicEngine
                          (the flag), commandQueue (WEB-4); api/: mapping (engine JSON → Track,
                          CandidateTrack), timeline (pure gapless schedule), player (Web Audio)
lib/route-dj/             reducer, selectors, positioning, constants
app/review/, components/review/   the listening room: ReviewApp (controller), ReviewRoom (three
                          versions), DuelRoom, DuelStage and DuelCards (the Transition Arena), DuelFollowUp (what
                          study pairs ask before the answer is sent), ResultsView, NewPair
lib/review/               its contract and client, pure state, outbox, player, real listening time,
                          duel drafts
pack/                     entry and Vite build of a listening pack's page: PackApp with PackReviewClient
                          and shared.ts (a Claude artifact's store) in place of the engine; packFiles.ts
                          reads its data, also when index.html is opened from disk
data/                     mock tracks and session (fixtures; UI must not import these)
tests/                    vitest: engine, reducer, export, app behaviour
```

## Verifying UI changes

Tests prove behaviour. Layout and motion need a look: start the `web` launch config and check
1440, 1024, 768 and 390 px widths; keyboard paths (arrows to move between candidates, Q to
queue, Space to play, Esc to close, ? for help) must keep working.
