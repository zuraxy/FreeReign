/**
 * The listening room's contract with the engine (`/api/review`, WEB-12). Nothing in a session
 * says which version is which until `state.revealed`.
 */
export type Mark = "bad" | "good" | "best";
export type Marks = Record<Mark, boolean>;
export type PairFit = "yes" | "unsure" | "no";
export type ReviewStatus =
  "new" | "draft" | "skipped" | "submitted_blank" | "completed";

export const REASONS = {
  double_beat: "Double beat",
  missing_beat: "Missing beat",
  vocal_crowding: "Voices clash",
  clipped_pickup: "Words cut off",
  bass: "Bass",
  harmony: "Harmony",
  style: "Style",
  length: "Length",
  processing: "Sound quality",
  payoff: "Payoff",
} as const;
export type Reason = keyof typeof REASONS;

export interface Comparison {
  comparison_id: string;
  set: string;
  mode: "versions" | "contrasts";
  pair: { a: string; b: string };
  tracks: { a: string; b: string };
  duration_ms: number;
  versions: number;
  available: boolean;
  session_id: string | null;
  status: ReviewStatus;
}

export interface Reveal {
  label: string;
  reason?: string;
  same_as?: string | null;
  why?: string;
  move?: string;
  faults?: Record<string, number>;
  unverified?: string[];
  critic?: { version: string; faults: string[] };
}

export interface Arm {
  arm: string;
  name: string;
  available: boolean;
  media_url: string | null;
  suggested_first: boolean;
  reveal?: Reveal;
}

export interface ArmState {
  marks: Marks;
  reasons: Reason[];
  note: string;
  played: [number, number][];
  plays: number;
  coverage: number;
  heard: boolean;
}

export interface Bookmark {
  id: string;
  arm: string;
  at_ms: number;
  reason: Reason | null;
}

export interface ReviewState {
  status: ReviewStatus;
  arms: Record<string, ArmState>;
  bookmarks: Bookmark[];
  pair_fit: PairFit | null;
  note: string;
  active: string | null;
  position_ms: number;
  first_play: string | null;
  revealed: boolean;
  edited_unblinded: boolean;
  submitted: boolean;
  complete: boolean;
}

export interface Session {
  session_id: string;
  comparison_id: string;
  reviewer: string;
  take: number;
  mode: "versions" | "contrasts";
  pair: { a: string; b: string };
  duration_ms: number;
  event_ms: number;
  required_ms: [number, number];
  question: string | null;
  arms: Arm[];
  revision: number;
  state: ReviewState;
}

export type ReviewAction =
  | {
      type: "play_interval";
      arm: string;
      start_ms: number;
      end_ms: number;
      wall_ms: number;
      starts: boolean;
    }
  | { type: "position_changed"; arm: string; at_ms: number }
  | {
      type: "bookmark_added";
      arm: string;
      id: string;
      at_ms: number;
      reason: Reason | null;
    }
  | { type: "bookmark_removed"; id: string }
  | { type: "marks_changed"; arm: string; marks: Partial<Marks> }
  | { type: "reasons_changed"; arm: string; reasons: Reason[] }
  | { type: "note_changed"; arm?: string; text: string }
  | { type: "pair_fit_changed"; fit: PairFit | null }
  | { type: "submit" }
  | { type: "skip" }
  | { type: "reveal" };

/** Sent with the revision it was made on, except for the ones that only add up. */
export type ReviewEvent = ReviewAction & {
  event_id: string;
  expected_revision?: number;
};

export interface Job {
  job_id: string;
  status:
    "queued" | "running" | "completed" | "partial" | "unavailable" | "failed";
  step: string;
  reason: string | null;
  comparison_id: string | null;
}

export interface Song {
  id: string;
  title: string;
  artist: string;
}

export interface Tally {
  shown: number;
  good: number;
  bad: number;
  mixed: number;
  no_verdict: number;
  best: number;
  rejected_favorite: number;
}

export interface Results {
  reviews: number;
  eligible: number;
  excluded: Record<string, number>;
  reviewers: Record<string, number>;
  pairs: number;
  versions: Record<string, Tally>;
  contrasts: Record<string, Record<string, Tally>>;
  all_rejected: number;
  disagreements: { contrast: string; label: string }[];
}

export interface ExportResult {
  name: string;
  folder: string;
  reviews: number;
  eligible: number;
}

export type Side = "left" | "right";
export type Outcome = Side | "both_good" | "both_bad" | "tie";

export interface SongCard {
  title: string;
  artist: string;
  bpm: number;
  camelot: string | null;
  genre: string | null;
}

/** Two versions of one transition. Nothing says how they differ, or why they were chosen. */
export interface Duel {
  duel_id: string;
  pair: { a: string; b: string };
  tracks: { a: string; b: string };
  songs: { a: SongCard | null; b: SongCard | null };
  duration_ms: number;
  event_ms: number;
  required_ms: [number, number];
  suggested_first: Side;
  media: Record<Side, string>;
  /** Loudness over time, 0-100; empty when it couldn't be measured. */
  waves: Record<Side, number[]>;
  /** Only pairs of the v4 study ask more. The text is the same for every pair: it can't hint. */
  ask?: { direction: string; task: string };
  /** When the two versions go to different next songs: each side's own. */
  ends?: Record<Side, { track: string; b: string; song?: SongCard | null }>;
}

export type Keep = Side | "both" | "neither" | "unsure";
export type Sure = "sure" | "unsure";
export type Tag =
  | "wrong_song"
  | "lost_momentum"
  | "a_early"
  | "a_late"
  | "a_fragment"
  | "b_early"
  | "b_late"
  | "b_weak"
  | "two_leads"
  | "harmony"
  | "pulse"
  | "bass"
  | "level"
  | "echo"
  | "other";

/** What a listener adds to their choice, before anything is shown. */
export interface DuelMore {
  keep: Keep | null;
  confidence: Sure | null;
  tags: Record<Side, Tag[]>;
  mark: { side: Side; ms: number } | null;
}

export interface SideResult {
  picks: number;
  technique: string;
  bars: number | null;
  seconds: number | null;
  leaves_s: number | null;
  enters_s: number | null;
}

/** What an answered duel was, and how everyone chose. Real listeners only. */
export interface DuelResult {
  duel_id: string;
  outcome: Outcome;
  listeners: number;
  tie: number;
  both_bad: number;
  both_good: number;
  left: SideResult;
  right: SideResult;
}

/** A listener's own words on a duel: on one version, or on the two together. */
export type DuelNotes = Record<Side | "both", string>;

export interface DuelQueue {
  total: number;
  answered: number;
  today: number; // this listener's answers today
  duel: Duel | null;
  result: DuelResult | null; // of the duel just answered
  notes: DuelNotes | null; // this listener's, on `duel`
  left?: OpenDuel[]; // everything still open, `duel` first
}

export interface OpenDuel {
  duel_id: string;
  pair: { a: string; b: string };
}

export interface DuelVote extends Partial<DuelMore> {
  vote_id: string;
  reviewer: string;
  duel_id: string;
  outcome: Outcome;
  played: Record<Side, [number, number][]>;
  first_play: Side | null;
}

/** The event was refused because the review moved on; `current` is how it is now. */
export class StaleReviewError extends Error {
  constructor(readonly current: Session | null) {
    super("The review changed in another window");
  }
}

/** The engine understood the request and refused it: sending it again won't help. */
export class RefusedError extends Error {}

/** What the Arena needs: the engine, or a listening pack (`PackReviewClient`). */
export interface DuelClient {
  /** Load clips whole before playing: for pages on a server that can't send parts of a file. */
  readonly wholeClips?: boolean;
  nextDuel(reviewer: string): Promise<DuelQueue>;
  /** Sending the same vote again is safe; the answer is its result and the next duel. */
  vote(vote: DuelVote): Promise<DuelQueue>;
  /** Puts a pair at the end of the queue. It isn't an answer. */
  skip(reviewer: string, duelId: string): Promise<DuelQueue>;
  /** Asks about this open pair now. */
  pick(reviewer: string, duelId: string): Promise<DuelQueue>;
  /** Notes can change at any time, also after the vote. The last text counts. */
  note(reviewer: string, duelId: string, notes: DuelNotes): Promise<void>;
  duelMediaUrl(duel: Duel, side: Side): string;
  coverUrl(trackId: string): string;
}

export interface ReviewClient extends DuelClient {
  comparisons(
    reviewer: string,
  ): Promise<{ comparisons: Comparison[]; can_render: boolean }>;
  open(
    comparisonId: string,
    reviewer: string,
    again?: boolean,
  ): Promise<Session>;
  session(sessionId: string): Promise<Session>;
  send(sessionId: string, event: ReviewEvent): Promise<Session>;
  mediaUrl(arm: Arm): string | null;
  songs(query: string): Promise<Song[]>;
  render(a: string, b: string): Promise<Job>;
  job(jobId: string): Promise<Job>;
  results(): Promise<Results>;
  exportReviews(includeNotes: boolean): Promise<ExportResult>;
  exportUrl(name: string): string;
}
