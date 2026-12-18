/**
 * The Arena without the engine: duels from a listening pack (`rdj learn pack`), for one invited
 * listener on a page away from the laptop. Answers are kept in the browser, sent to the page's
 * own store where the viewer may write there, and can always be given as text (`rdj learn receive`).
 */
import { onDisk } from "@/lib/review/packFiles";
import type {
  Duel,
  DuelClient,
  DuelNotes,
  DuelQueue,
  DuelResult,
  DuelVote,
  Side,
} from "@/lib/review/types";

export interface Pack {
  schema: number;
  manifest?: string; // which stored duels this pack was made from
  pack: string;
  listener: string;
  earlier?: string[]; // this listener's packs before it
  duels: Duel[];
  covers: Record<string, string>;
}

export type PackVote = Omit<DuelVote, "reviewer"> & { answered: string };
/** What a duel was, and the votes there were when the pack was made. */
export type PackResult = Omit<DuelResult, "outcome">;

export interface PackNote {
  duel_id: string;
  notes: DuelNotes;
  written: string;
}

export interface SharedAnswers {
  load(): Promise<{ votes: PackVote[]; notes: PackNote[] }>;
  save(vote: PackVote): Promise<void>;
  saveNote(note: PackNote): Promise<void>;
}

const PREFIX = "rdj-pack:";
const NOTES = "rdj-pack-notes:";
const SKIPPED = "rdj-pack-skipped:";

export class PackReviewClient implements DuelClient {
  /** Called when answers were added or sent. */
  changed: () => void = () => undefined;
  readonly wholeClips = !onDisk(); // a page opened from disk can seek, and may not fetch
  private votes: PackVote[];
  private notes: PackNote[];
  private skipped: string[]; // comes back last, in this order
  private shared: SharedAnswers | null = null;
  private readonly sent = new Set<string>();
  private readonly sentNotes = new Map<string, string>(); // duel → when that text was written
  private sending: Promise<void> = Promise.resolve();

  constructor(
    private readonly pack: Pack,
    private readonly readResult: (duelId: string) => Promise<PackResult>,
    private readonly storage: Storage | null, // null: only looking, nothing is kept
  ) {
    this.votes = this.kept<PackVote>(PREFIX);
    this.notes = this.kept<PackNote>(NOTES);
    this.skipped = this.kept<string>(SKIPPED);
    this.takeOver();
  }

  /** Answers that this browser still has from the listener's earlier packs. */
  private takeOver() {
    const mine = new Set(this.pack.duels.map((d) => d.duel_id));
    const votes = new Map<string, PackVote>();
    const notes = new Map<string, PackNote>();
    for (const id of this.pack.earlier ?? []) {
      for (const v of this.kept<PackVote>(PREFIX, id))
        if (!votes.has(v.duel_id)) votes.set(v.duel_id, v); // the first answer counts
      for (const n of this.kept<PackNote>(NOTES, id)) notes.set(n.duel_id, n);
    }
    for (const v of this.votes) votes.delete(v.duel_id);
    for (const n of this.notes) notes.delete(n.duel_id);
    const fresh = [...votes.values()].filter((v) => mine.has(v.duel_id));
    const words = [...notes.values()].filter((n) => mine.has(n.duel_id));
    if (fresh.length) this.add(fresh);
    if (words.length) this.addNotes(words);
  }

  get unsent() {
    const votes = this.votes.filter((v) => !this.sent.has(v.duel_id));
    return votes.length + this.notes.filter((n) => !this.noteSent(n)).length;
  }

  get connected() {
    return this.shared !== null;
  }

  answers() {
    const { pack, listener, manifest } = this.pack;
    const from = manifest ? { pack, manifest } : { pack };
    return { ...from, listener, votes: this.votes, notes: this.notes };
  }

  async nextDuel(): Promise<DuelQueue> {
    return this.queue(null);
  }

  async vote(vote: DuelVote): Promise<DuelQueue> {
    let own = this.votes.find((v) => v.duel_id === vote.duel_id);
    if (!own) {
      const said: Partial<DuelVote> = { ...vote };
      delete said.reviewer; // the pack says who it is for
      own = {
        ...(said as Omit<DuelVote, "reviewer">),
        answered: new Date().toISOString(),
      };
      this.add([own]);
      void this.send();
    }
    const was = await this.readResult(own.duel_id).catch(() => null);
    return this.queue(was && withOwn(was, own.outcome));
  }

  async skip(_: string, duelId: string): Promise<DuelQueue> {
    this.skipped = [...this.skipped.filter((id) => id !== duelId), duelId];
    this.keep(SKIPPED, this.skipped);
    return this.queue(null);
  }

  async pick(_: string, duelId: string): Promise<DuelQueue> {
    return this.queue(null, duelId);
  }

  async note(_: string, duelId: string, notes: DuelNotes): Promise<void> {
    const was = this.notes.find((n) => n.duel_id === duelId);
    if (JSON.stringify(was?.notes) === JSON.stringify(notes)) return;
    const written = new Date().toISOString();
    this.addNotes([{ duel_id: duelId, notes, written }]);
    void this.send();
  }

  duelMediaUrl(duel: Duel, side: Side) {
    return duel.media[side];
  }

  coverUrl(trackId: string) {
    return this.pack.covers[trackId] ?? "covers/none";
  }

  /** Use the page's store too. True when it had answers from elsewhere. */
  async connect(shared: SharedAnswers): Promise<boolean> {
    const there = await shared.load();
    for (const vote of there.votes) this.sent.add(vote.duel_id);
    for (const n of there.notes) this.sentNotes.set(n.duel_id, n.written);
    const fresh = there.votes.filter(
      (v) => !this.votes.some((own) => own.duel_id === v.duel_id),
    );
    const newer = there.notes.filter(
      (n) =>
        !this.notes.some(
          (own) => own.duel_id === n.duel_id && own.written >= n.written,
        ),
    );
    this.shared = shared;
    this.add(fresh);
    this.addNotes(newer);
    await this.send();
    return fresh.length + newer.length > 0;
  }

  /** Send what is waiting, one at a time. What fails stays, and goes with the next one. */
  private send(): Promise<void> {
    this.sending = this.sending.then(async () => {
      if (!this.shared) return;
      try {
        for (const vote of this.votes) {
          if (this.sent.has(vote.duel_id)) continue;
          await this.shared.save(vote);
          this.sent.add(vote.duel_id);
        }
        for (const note of this.notes) {
          if (this.noteSent(note)) continue;
          await this.shared.saveNote(note);
          this.sentNotes.set(note.duel_id, note.written);
        }
      } catch {
        // Offline, or not allowed to write here
      }
      this.changed();
    });
    return this.sending;
  }

  private noteSent(note: PackNote) {
    return this.sentNotes.get(note.duel_id) === note.written;
  }

  private add(votes: PackVote[]) {
    this.votes = [...this.votes, ...votes];
    this.keep(PREFIX, this.votes);
  }

  private addNotes(notes: PackNote[]) {
    const replaced = new Set(notes.map((n) => n.duel_id));
    this.notes = [
      ...this.notes.filter((n) => !replaced.has(n.duel_id)),
      ...notes,
    ];
    this.keep(NOTES, this.notes);
  }

  private keep(prefix: string, rows: unknown[]) {
    try {
      this.storage?.setItem(prefix + this.pack.pack, JSON.stringify(rows));
    } catch {
      // Storage full or blocked: the answers are still in memory, to send or copy
    }
    this.changed();
  }

  private kept<T>(prefix: string, pack = this.pack.pack): T[] {
    try {
      const text = this.storage?.getItem(prefix + pack);
      return text ? (JSON.parse(text) as T[]) : [];
    } catch {
      return [];
    }
  }

  private queue(result: DuelResult | null, first?: string): DuelQueue {
    const done = new Set(this.votes.map((v) => v.duel_id));
    const late = (d: Duel) =>
      d.duel_id === first ? -2 : this.skipped.indexOf(d.duel_id);
    const left = this.pack.duels
      .filter((d) => !done.has(d.duel_id))
      .sort((x, y) => late(x) - late(y));
    const today = new Date().toDateString();
    return {
      total: this.pack.duels.length,
      answered: this.pack.duels.length - left.length,
      today: this.votes.filter(
        (v) => new Date(v.answered).toDateString() === today,
      ).length,
      duel: left[0] ?? null,
      left: left.map(({ duel_id, pair }) => ({ duel_id, pair })),
      result,
      notes:
        this.notes.find((n) => n.duel_id === left[0]?.duel_id)?.notes ?? null,
    };
  }
}

function withOwn(was: PackResult, outcome: DuelVote["outcome"]): DuelResult {
  const picked = (side: Side) => ({
    ...was[side],
    picks: was[side].picks + (outcome === side ? 1 : 0),
  });
  return {
    ...was,
    outcome,
    listeners: was.listeners + 1,
    tie: was.tie + (outcome === "tie" ? 1 : 0),
    both_bad: was.both_bad + (outcome === "both_bad" ? 1 : 0),
    both_good: was.both_good + (outcome === "both_good" ? 1 : 0),
    left: picked("left"),
    right: picked("right"),
  };
}
