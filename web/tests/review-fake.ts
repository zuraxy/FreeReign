/** An in-memory listening room for tests: it behaves like the engine (`reviewdb.py`). */
import { applyAction, needsRevision } from "@/lib/review/state";
import {
  RefusedError,
  StaleReviewError,
  type Arm,
  type Comparison,
  type Duel,
  type DuelNotes,
  type DuelQueue,
  type DuelResult,
  type DuelVote,
  type Job,
  type ReviewAction,
  type ReviewClient,
  type ReviewEvent,
  type Session,
  type Side,
} from "@/lib/review/types";

export function blankSession(id = "s1", missing: string[] = []): Session {
  const names = ["A", "B", "C"];
  return {
    session_id: id,
    comparison_id: "c1",
    reviewer: "ann",
    take: 1,
    mode: "versions",
    pair: { a: "First Song", b: "Second Song" },
    duration_ms: 40000,
    event_ms: 20000,
    required_ms: [10000, 30000],
    question: null,
    revision: 0,
    arms: names.map((name) => ({
      arm: `${id}-${name}`,
      name,
      available: !missing.includes(name),
      media_url: missing.includes(name) ? null : `/media/${id}-${name}`,
      suggested_first: name === "B",
    })),
    state: {
      status: "draft",
      arms: Object.fromEntries(
        names.map((name) => [
          `${id}-${name}`,
          {
            marks: { bad: false, good: false, best: false },
            reasons: [],
            note: "",
            played: [],
            plays: 0,
            coverage: 0,
            heard: false,
          },
        ]),
      ),
      bookmarks: [],
      pair_fit: null,
      note: "",
      active: null,
      position_ms: 0,
      first_play: null,
      revealed: false,
      edited_unblinded: false,
      submitted: false,
      complete: false,
    },
  };
}

export class FakeReviewClient implements ReviewClient {
  current: Session;
  sent: ReviewEvent[] = [];
  offline = false;
  crowd: Partial<DuelResult> = {};
  refuse: string | null = null;
  loseReply = false;
  jobs: Job[] = [];
  votes: DuelVote[] = [];
  notes = new Map<string, DuelNotes>();
  duels: Duel[] = ["d1", "d2"].map((id) => ({
    duel_id: id,
    pair: { a: "Third Song", b: "Fourth Song" },
    tracks: { a: "t3", b: "t4" },
    songs: {
      a: {
        title: "Third Song",
        artist: "Cy",
        bpm: 124.2,
        camelot: "7A",
        genre: "House",
      },
      b: null,
    },
    waves: { left: [20, 60, 100], right: [] },
    duration_ms: 30000,
    event_ms: 15000,
    required_ms: [4000, 26000],
    suggested_first: "right",
    media: { left: `/duel/${id}-l`, right: `/duel/${id}-r` },
  }));
  private seen = new Set<string>();

  constructor(session = blankSession()) {
    this.current = session;
  }

  async comparisons() {
    const row: Comparison = {
      comparison_id: "c1",
      set: "pilot",
      mode: "versions",
      pair: this.current.pair,
      tracks: { a: "t1", b: "t2" },
      duration_ms: 40000,
      versions: 3,
      available: true,
      session_id: null,
      status: "new",
    };
    const other = { ...row, comparison_id: "c2", mode: "contrasts" as const };
    return {
      comparisons: [row, { ...other, versions: 1, available: false }],
      can_render: true,
    };
  }

  async open() {
    return this.current;
  }

  async session() {
    return this.current;
  }

  async send(_: string, event: ReviewEvent): Promise<Session> {
    if (this.offline) throw new TypeError("Failed to fetch");
    if (this.refuse) throw new RefusedError(this.refuse);
    if (this.seen.has(event.event_id)) return this.current;
    if (needsRevision(event)) {
      if (event.expected_revision !== this.current.revision) {
        throw new StaleReviewError(this.current);
      }
    }
    this.seen.add(event.event_id);
    this.sent.push(event);
    this.change(event);
    if (this.loseReply) {
      this.loseReply = false;
      throw new TypeError("Failed to fetch");
    }
    return this.current;
  }

  /** As if done by someone else, or by an accepted event. */
  change(action: ReviewAction) {
    const next = applyAction(this.current, action);
    const revision = this.current.revision + (needsRevision(action) ? 1 : 0);
    this.current = { ...next, revision };
    if (action.type === "reveal") {
      this.current = {
        ...this.current,
        state: { ...this.current.state, revealed: true },
        arms: this.current.arms.map((arm, i) => ({
          ...arm,
          reveal: { label: `rule-${i + 1}`, faults: {}, why: "" },
        })),
      };
    }
  }

  mediaUrl(arm: Arm) {
    return arm.media_url;
  }

  async songs(query: string) {
    return [
      { id: "x", title: "Alpha", artist: "One" },
      { id: "y", title: "Beta", artist: "Two" },
    ].filter((song) => song.title.toLowerCase().includes(query.toLowerCase()));
  }

  async render(): Promise<Job> {
    const job: Job = {
      job_id: "j1",
      status: "completed",
      step: "done",
      reason: null,
      comparison_id: "c1",
    };
    this.jobs.push(job);
    return job;
  }

  async job() {
    return this.jobs[0]!;
  }

  skipped: string[] = [];

  async skip(_: string, duelId: string) {
    this.skipped = [...this.skipped.filter((id) => id !== duelId), duelId];
    return this.queue(null);
  }

  picked: string | null = null;

  async pick(_: string, duelId: string) {
    this.picked = duelId;
    return this.queue(null);
  }

  async nextDuel() {
    return this.queue(null);
  }

  private queue(result: DuelResult | null): DuelQueue {
    const open = this.duels.filter(
      (d) => !this.votes.some((v) => v.duel_id === d.duel_id),
    );
    const late = (d: Duel) => this.skipped.indexOf(d.duel_id);
    const first = (d: Duel) => (d.duel_id === this.picked ? -2 : late(d));
    const left = [...open].sort((x, y) => first(x) - first(y));
    return {
      total: this.duels.length,
      answered: this.duels.length - left.length,
      today: this.votes.length,
      result,
      duel: left[0] ?? null,
      left: left.map(({ duel_id, pair }) => ({ duel_id, pair })),
      notes: (left[0] && this.notes.get(left[0].duel_id)) ?? null,
    };
  }

  async vote(vote: DuelVote) {
    if (this.offline) throw new TypeError("Failed to fetch");
    if (!this.votes.some((v) => v.vote_id === vote.vote_id)) {
      this.votes.push(vote);
    }
    const side = {
      picks: 0,
      technique: "Gradual blend",
      bars: 8,
      seconds: 15.5,
      leaves_s: 100,
      enters_s: 46,
    };
    return this.queue({
      duel_id: vote.duel_id,
      outcome: vote.outcome,
      listeners: 1,
      tie: 0,
      both_bad: 0,
      both_good: 0,
      left: { ...side, picks: vote.outcome === "left" ? 1 : 0 },
      right: { ...side, technique: "Straight cut", bars: 0, seconds: 0 },
      ...this.crowd,
    });
  }

  async note(_: string, duelId: string, notes: DuelNotes) {
    if (this.offline) throw new TypeError("Failed to fetch");
    this.notes.set(duelId, notes);
  }

  duelMediaUrl(duel: Duel, side: Side) {
    return duel.media[side];
  }

  coverUrl(trackId: string) {
    return `/covers/${trackId}`;
  }

  async results() {
    const tally = { shown: 1, good: 0, bad: 1, mixed: 0, no_verdict: 0 };
    return {
      reviews: 2,
      eligible: 1,
      excluded: { partial: 1 },
      reviewers: { "r-1": 1 },
      pairs: 1,
      versions: { "rule-3": { ...tally, best: 1, rejected_favorite: 1 } },
      contrasts: {},
      all_rejected: 0,
      disagreements: [],
    };
  }

  async exportReviews() {
    return { name: "e1", folder: "/lab/exports/e1", reviews: 2, eligible: 1 };
  }

  exportUrl(name: string) {
    return `/export/${name}`;
  }
}
