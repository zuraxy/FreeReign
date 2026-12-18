/** What a listener has done with the open duel, kept in the browser until it is answered. */
import { coverage, mergeSpans } from "@/lib/review/state";
import type { Duel, DuelNotes, DuelVote, Side } from "@/lib/review/types";

const PREFIX = "rdj-duel:";
const NOTES = "rdj-notes:";
export const SIDES: Side[] = ["left", "right"];

export interface DuelDraft {
  duel_id: string;
  played: Record<Side, [number, number][]>;
  first_play: Side | null;
  vote: DuelVote | null; // answered, but the engine hasn't confirmed it
}

export const blankDraft = (duelId: string): DuelDraft => ({
  duel_id: duelId,
  played: { left: [], right: [] },
  first_play: null,
  vote: null,
});

export function loadDraft(listener: string): DuelDraft | null {
  try {
    const text = window.localStorage.getItem(PREFIX + listener);
    return text ? (JSON.parse(text) as DuelDraft) : null;
  } catch {
    return null;
  }
}

export function saveDraft(listener: string, draft: DuelDraft | null) {
  try {
    if (draft)
      window.localStorage.setItem(PREFIX + listener, JSON.stringify(draft));
    else window.localStorage.removeItem(PREFIX + listener);
  } catch {
    // Private window or full storage: the duel still works, a refresh starts it over
  }
}

export const played = (
  draft: DuelDraft,
  side: Side,
  span: [number, number],
): DuelDraft => ({
  ...draft,
  first_play: draft.first_play ?? side,
  played: { ...draft.played, [side]: mergeSpans(draft.played[side], span) },
});

/** Some of the transition was played. An answer teaches the engine only if that is so for both. */
export const tried = (draft: DuelDraft, duel: Duel, side: Side) =>
  coverage(draft.played[side], duel.required_ms) > 0;

export const blankNotes = (): DuelNotes => ({ left: "", right: "", both: "" });

/** Notes that haven't arrived yet, by duel. */
export type WaitingNotes = Record<string, DuelNotes>;

export function loadWaitingNotes(listener: string): WaitingNotes {
  try {
    const text = window.localStorage.getItem(NOTES + listener);
    return text ? (JSON.parse(text) as WaitingNotes) : {};
  } catch {
    return {};
  }
}

export function saveWaitingNotes(listener: string, waiting: WaitingNotes) {
  try {
    if (Object.keys(waiting).length)
      window.localStorage.setItem(NOTES + listener, JSON.stringify(waiting));
    else window.localStorage.removeItem(NOTES + listener);
  } catch {
    // As above: they are still sent, only a refresh before that loses them
  }
}
