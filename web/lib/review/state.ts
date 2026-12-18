/** Pure: the session as the listener sees it, the engine's state plus what isn't saved yet. */
import type {
  ArmState,
  ReviewAction,
  ReviewState,
  Session,
} from "@/lib/review/types";

export const HEARD_SHARE = 0.9;
const ADDS = new Set([
  "play_interval",
  "position_changed",
  "bookmark_added",
  "bookmark_removed",
]);

export const needsRevision = (action: { type: string }) =>
  !ADDS.has(action.type);

export function mergeSpans(
  spans: [number, number][],
  next: [number, number],
): [number, number][] {
  const out: [number, number][] = [];
  for (const [lo, hi] of [...spans, next].sort((x, y) => x[0] - y[0])) {
    const last = out.at(-1);
    if (last && lo <= last[1] + 60) last[1] = Math.max(last[1], hi);
    else out.push([lo, hi]);
  }
  return out;
}

export function coverage(
  spans: [number, number][],
  [lo, hi]: [number, number],
): number {
  const got = spans.reduce(
    (sum, [a, b]) => sum + Math.max(0, Math.min(b, hi) - Math.max(a, lo)),
    0,
  );
  return got / Math.max(hi - lo, 1);
}

function withArm(
  state: ReviewState,
  arm: string | undefined,
  change: (arm: ArmState) => Partial<ArmState>,
): ReviewState {
  const old = arm === undefined ? undefined : state.arms[arm];
  if (!arm || !old) return state;
  return {
    ...state,
    arms: { ...state.arms, [arm]: { ...old, ...change(old) } },
  };
}

/** One action on the state, the same way the engine applies it (`reviewdb.apply`). */
export function applyAction(session: Session, action: ReviewAction): Session {
  let state = session.state;
  switch (action.type) {
    case "play_interval":
      state = withArm(state, action.arm, (arm) => {
        const played = mergeSpans(arm.played, [action.start_ms, action.end_ms]);
        const share = coverage(played, session.required_ms);
        return {
          played,
          plays: arm.plays + (action.starts ? 1 : 0),
          coverage: share,
          heard: share >= HEARD_SHARE,
        };
      });
      state = { ...state, first_play: state.first_play ?? action.arm };
      break;
    case "position_changed":
      state = { ...state, active: action.arm, position_ms: action.at_ms };
      break;
    case "bookmark_added": {
      const { id, arm, at_ms, reason } = action;
      const others = state.bookmarks.filter((mark) => mark.id !== id);
      state = { ...state, bookmarks: [...others, { id, arm, at_ms, reason }] };
      break;
    }
    case "bookmark_removed":
      state = {
        ...state,
        bookmarks: state.bookmarks.filter((mark) => mark.id !== action.id),
      };
      break;
    case "marks_changed":
      // Each mark is its own switch: setting one never clears another.
      state = withArm(state, action.arm, (arm) => ({
        marks: { ...arm.marks, ...action.marks },
      }));
      break;
    case "reasons_changed":
      state = withArm(state, action.arm, () => ({ reasons: action.reasons }));
      break;
    case "note_changed":
      state = action.arm
        ? withArm(state, action.arm, () => ({ note: action.text }))
        : { ...state, note: action.text };
      break;
    case "pair_fit_changed":
      state = { ...state, pair_fit: action.fit };
      break;
    case "submit": {
      const marked = Object.values(state.arms).some((arm) =>
        Object.values(arm.marks).some(Boolean),
      );
      const status = marked ? "completed" : "submitted_blank";
      state = { ...state, submitted: true, status };
      break;
    }
    case "skip":
      state = { ...state, status: "skipped" };
      break;
    case "reveal": // only the engine knows the versions: wait for its answer
      break;
  }
  const complete = session.arms.every(
    (arm) => arm.available && state.arms[arm.arm]?.heard,
  );
  return { ...session, state: { ...state, complete } };
}

export const project = (session: Session, unsaved: ReviewAction[]): Session =>
  unsaved.reduce(applyAction, session);

/** "+3.2 s" and "−3.2 s" around the moment B takes over. */
export function fromEvent(atMs: number, eventMs: number): string {
  const s = (atMs - eventMs) / 1000;
  const sign = s < -0.05 ? "−" : s > 0.05 ? "+" : "";
  return `${sign}${Math.abs(s).toFixed(1)} s`;
}
