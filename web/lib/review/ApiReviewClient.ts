/** `ReviewClient` over the local engine's `/api/review` (`rdj serve`). */
import {
  RefusedError,
  StaleReviewError,
  type Arm,
  type Comparison,
  type Duel,
  type DuelNotes,
  type DuelQueue,
  type DuelVote,
  type ExportResult,
  type Job,
  type Results,
  type ReviewClient,
  type ReviewEvent,
  type Session,
  type Side,
  type Song,
} from "@/lib/review/types";
import { DEFAULT_API_URL } from "@/lib/music-engine/createMusicEngine";

export class ApiReviewClient implements ReviewClient {
  constructor(
    private readonly baseUrl: string = process.env.NEXT_PUBLIC_RDJ_API_URL ||
      DEFAULT_API_URL,
    private readonly fetcher: typeof fetch = (...args) => fetch(...args),
    /** The one duel set to ask about (`/review?set=…`). Study sets are only shown by name. */
    private readonly set: string | null = null,
  ) {}

  private skipped: string[] = [];

  private get scope() {
    return {
      ...(this.set ? { set: this.set } : {}),
      ...(this.skipped.length ? { skipped: this.skipped } : {}),
    };
  }

  private async ask<T>(path: string, body?: unknown): Promise<T> {
    const response = await this.fetcher(
      `${this.baseUrl}${path}`,
      body === undefined
        ? { cache: "no-store" }
        : {
            method: "POST",
            headers: { "Content-Type": "application/json" },
            body: JSON.stringify(body),
          },
    );
    if (response.ok) return (await response.json()) as T;
    const problem = (await response.json().catch(() => ({}))) as {
      detail?: unknown;
      current?: Session | null;
    };
    if (response.status === 409 && "current" in problem) {
      throw new StaleReviewError(problem.current ?? null);
    }
    const detail =
      typeof problem.detail === "string"
        ? problem.detail
        : `the engine answered ${response.status}`;
    if (response.status >= 400 && response.status < 500) {
      throw new RefusedError(detail);
    }
    throw new Error(detail);
  }

  comparisons(reviewer: string) {
    const query = new URLSearchParams({ reviewer });
    return this.ask<{ comparisons: Comparison[]; can_render: boolean }>(
      `/api/review/pairs?${query}`,
    );
  }

  open(comparisonId: string, reviewer: string, again = false) {
    const body = { comparison_id: comparisonId, reviewer, again };
    return this.ask<Session>("/api/review/sessions", body);
  }

  session(sessionId: string) {
    return this.ask<Session>(`/api/review/sessions/${sessionId}`);
  }

  send(sessionId: string, event: ReviewEvent) {
    const path = `/api/review/sessions/${sessionId}/events`;
    return this.ask<Session>(path, event);
  }

  mediaUrl(arm: Arm) {
    return arm.media_url ? `${this.baseUrl}${arm.media_url}` : null;
  }

  songs(query: string) {
    const params = new URLSearchParams({ q: query, limit: "8" });
    return this.ask<Song[]>(`/api/tracks?${params}`);
  }

  render(a: string, b: string) {
    return this.ask<Job>("/api/review/jobs", { a, b });
  }

  job(jobId: string) {
    return this.ask<Job>(`/api/review/jobs/${jobId}`);
  }

  nextDuel(reviewer: string) {
    return this.ask<DuelQueue>("/api/review/duels/next", {
      reviewer,
      ...this.scope,
    });
  }

  skip(reviewer: string, duelId: string) {
    this.skipped = [...this.skipped.filter((id) => id !== duelId), duelId];
    return this.nextDuel(reviewer);
  }

  pick(reviewer: string, duelId: string) {
    return this.ask<DuelQueue>("/api/review/duels/next", {
      reviewer,
      ...this.scope,
      first: duelId,
    });
  }

  vote(vote: DuelVote) {
    return this.ask<DuelQueue>("/api/review/duels/votes", {
      ...vote,
      ...this.scope,
    });
  }

  async note(reviewer: string, duelId: string, notes: DuelNotes) {
    const body = { reviewer, duel_id: duelId, notes };
    await this.ask<{ saved: boolean }>("/api/review/duels/notes", body);
  }

  duelMediaUrl(duel: Duel, side: Side) {
    return `${this.baseUrl}${duel.media[side]}`;
  }

  coverUrl(trackId: string) {
    return `${this.baseUrl}/api/review/covers/${encodeURIComponent(trackId)}`;
  }

  results() {
    return this.ask<Results>("/api/review/results");
  }

  exportReviews(includeNotes: boolean) {
    const body = { include_notes: includeNotes };
    return this.ask<ExportResult>("/api/review/export", body);
  }

  exportUrl(name: string) {
    return `${this.baseUrl}/api/review/export/${name}`;
  }
}
