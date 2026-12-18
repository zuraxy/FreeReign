/**
 * Everything the listener does, on its way to the engine (WEB-12). One event is sent at a time,
 * in order. What isn't acknowledged yet is also kept in browser storage, so a refresh or a lost
 * connection doesn't lose it; the engine's database is the record. Each event has its own ID,
 * so sending one twice is harmless.
 */
import { needsRevision, project } from "@/lib/review/state";
import {
  RefusedError,
  StaleReviewError,
  type ReviewAction,
  type ReviewClient,
  type ReviewEvent,
  type Session,
} from "@/lib/review/types";

export type SaveState = "saved" | "saving" | "retrying";

export interface OutboxView {
  session: Session; // the engine's state with the unsaved events on top
  save: SaveState;
  notice: string | null;
}

const PREFIX = "rdj-review-outbox:";
const RETRY_MS = [1000, 2000, 5000, 10000];

export const newId = () => {
  const bytes = crypto.getRandomValues(new Uint8Array(12));
  return Array.from(bytes, (b) => b.toString(16).padStart(2, "0")).join("");
};

export class Outbox {
  private pending: ReviewEvent[];
  private acknowledged: Session;
  private sending = false;
  private failures = 0;
  private timer: ReturnType<typeof setTimeout> | null = null;
  private closed = false;
  private notice: string | null = null;
  private readonly key: string;

  constructor(
    private readonly client: ReviewClient,
    session: Session,
    private readonly changed: (view: OutboxView) => void,
    private readonly storage: Storage | null = null,
  ) {
    this.acknowledged = session;
    this.key = `${PREFIX}${session.session_id}:${newId()}`;
    this.pending = this.leftovers();
    this.keep();
    void this.pump();
  }

  get view(): OutboxView {
    return {
      session: project(this.acknowledged, this.pending),
      save: !this.pending.length
        ? "saved"
        : this.failures
          ? "retrying"
          : "saving",
      notice: this.notice,
    };
  }

  add(action: ReviewAction) {
    const event: ReviewEvent = { ...action, event_id: newId() };
    if (needsRevision(action)) {
      const ahead = this.pending.filter(needsRevision).length;
      event.expected_revision = this.acknowledged.revision + ahead;
    }
    this.pending.push(event);
    this.keep();
    this.notice = null;
    this.emit();
    void this.pump();
  }

  retryNow() {
    if (this.timer) clearTimeout(this.timer);
    this.timer = null;
    void this.pump();
  }

  /** The page moves on: what is waiting is still sent, but nothing is reported or retried. */
  close() {
    this.closed = true;
    if (this.timer) clearTimeout(this.timer);
  }

  private async pump(): Promise<void> {
    if (this.sending || this.timer) return;
    this.sending = true;
    try {
      while (this.pending.length) {
        const event = this.pending[0]!;
        try {
          this.acknowledged = await this.client.send(
            this.acknowledged.session_id,
            event,
          );
          this.failures = 0;
          this.pending = this.pending.filter((e) => e !== event);
        } catch (error) {
          if (error instanceof StaleReviewError) {
            await this.fellBehind(error);
          } else if (error instanceof RefusedError) {
            this.pending = this.pending.filter((e) => e !== event);
            // Edits made after it were counted on it being saved
            if (needsRevision(event)) this.dropEdits();
            this.acknowledged = await this.latest();
            this.notice = `Your last change wasn't saved: ${error.message}`;
          } else {
            const wait =
              RETRY_MS[Math.min(this.failures, RETRY_MS.length - 1)]!;
            this.failures += 1;
            if (!this.closed) {
              this.timer = setTimeout(() => {
                this.timer = null;
                void this.pump();
              }, wait);
            }
            return;
          }
        }
        this.keep();
        this.emit();
      }
    } finally {
      this.sending = false;
      this.emit();
    }
  }

  private async fellBehind(error: StaleReviewError) {
    this.dropEdits();
    this.acknowledged = error.current ?? (await this.latest());
    this.notice =
      "This review was changed in another window. Here is the latest version; make your last change again if you still want it.";
  }

  private dropEdits() {
    this.pending = this.pending.filter((e) => !needsRevision(e));
  }

  private async latest(): Promise<Session> {
    try {
      return await this.client.session(this.acknowledged.session_id);
    } catch {
      return this.acknowledged;
    }
  }

  private emit() {
    if (!this.closed) this.changed(this.view);
  }

  private keep() {
    try {
      if (this.pending.length) {
        this.storage?.setItem(this.key, JSON.stringify(this.pending));
      } else this.storage?.removeItem(this.key);
    } catch {
      // Storage full or blocked: events still go out from memory
    }
  }

  /** Events that an earlier page couldn't send. */
  private leftovers(): ReviewEvent[] {
    const found: ReviewEvent[] = [];
    if (!this.storage) return found;
    const session = `${PREFIX}${this.acknowledged.session_id}:`;
    const keys = Array.from({ length: this.storage.length }, (_, i) =>
      this.storage!.key(i),
    );
    for (const key of keys) {
      if (!key?.startsWith(session)) continue;
      try {
        found.push(...(JSON.parse(this.storage.getItem(key) ?? "[]") as []));
      } catch {
        // Not ours to read: drop it
      }
      this.storage.removeItem(key);
    }
    return found;
  }
}

/** Send what earlier visits couldn't, for any review. */
export async function sendLeftovers(client: ReviewClient, storage: Storage) {
  const sessions = new Set<string>();
  for (let i = 0; i < storage.length; i += 1) {
    const key = storage.key(i);
    if (key?.startsWith(PREFIX)) sessions.add(key.split(":")[1]!);
  }
  for (const id of sessions) {
    try {
      const session = await client.session(id);
      new Outbox(client, session, () => undefined, storage).close();
    } catch (error) {
      if (!(error instanceof RefusedError)) return; // the engine is away: next time
    }
  }
}
