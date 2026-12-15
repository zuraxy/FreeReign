/**
 * `MusicEngine` backed by the engine API (`rdj serve`, ENG-007) with real audio.
 *
 * The session (current song, queue, history) lives here, as in `MockMusicEngine`; the engine
 * answers library questions and renders transitions. Playback is A's original → the rendered
 * segment → B's original, gapless (D5, `api/player.ts`).
 *
 * How it fits the unchanged contract:
 * - The controller ticks once a second with `seek(position + 1)`. A seek within
 *   `TICK_TOLERANCE_S` of the real position is read as a clock tick: it moves nothing and
 *   returns the real position. A larger jump is a real seek.
 * - With a transition prepared, the current song's reported position reaches its duration when
 *   B's entry downbeat sounds, so the controller advances the route at that moment, while the
 *   audio, already scheduled, carries on into B without a gap.
 * - Next pressed before the transition point jumps straight into the rendered segment.
 */
import type { MusicEngine } from "@/lib/music-engine/MusicEngine";
import {
  slotCandidates,
  toTrack,
  type ApiNext,
  type ApiTrack,
  type ApiTransition,
} from "@/lib/music-engine/api/mapping";
import {
  WebAudioRoutePlayer,
  type PlayerTransition,
  type RoutePlayer,
} from "@/lib/music-engine/api/player";
import {
  bPositionAt,
  flipTime,
  type TransitionTiming,
} from "@/lib/music-engine/api/timeline";
import type {
  CandidateTrack,
  PlaybackState,
  QueueMutationResult,
  RouteDJSession,
  RouteMode,
  Track,
  TransitionPreparationState,
} from "@/lib/music-engine/types";

export const TICK_TOLERANCE_S = 2.5;
const NEXT_K = 24;
const MOVE_NAMES: Record<string, string> = { cut: "Cut", echo_out: "Echo out" };

export interface ApiMusicEngineOptions {
  baseUrl: string;
  fetcher?: typeof fetch;
  player?: RoutePlayer;
  startTrackId?: string;
  random?: () => number;
}

interface Prepared {
  aKey: string;
  nextId: string;
  timing: TransitionTiming;
  segmentUrl: string;
  nextUrl: string;
}

const clone = <T>(value: T): T => structuredClone(value);

const formatTime = (seconds: number) =>
  `${Math.floor(seconds / 60)}:${String(Math.floor(seconds % 60)).padStart(2, "0")}`;

export class ApiMusicEngine implements MusicEngine {
  private readonly baseUrl: string;
  private readonly fetcher: typeof fetch;
  private readonly player: RoutePlayer;
  private readonly random: () => number;
  private readonly startTrackId?: string;
  private session: RouteDJSession | null = null;
  private readonly tracks = new Map<string, Track>();
  private prepared: Prepared | null = null;
  private carry: Prepared | null = null; // advanced through a transition; clock still A's
  private eventIndex = 0;

  constructor(options: ApiMusicEngineOptions) {
    this.baseUrl = options.baseUrl.replace(/\/$/, "");
    this.fetcher = options.fetcher ?? fetch.bind(globalThis);
    this.player = options.player ?? new WebAudioRoutePlayer(this.fetcher);
    this.random = options.random ?? Math.random;
    this.startTrackId = options.startTrackId;
  }

  // ------------------------------------------------------------------ helpers

  private url(path: string) {
    return `${this.baseUrl}${path}`;
  }

  private audioUrl(trackId: string) {
    return this.url(`/api/audio/${encodeURIComponent(trackId)}`);
  }

  private async get<T>(path: string): Promise<T> {
    const response = await this.fetcher(this.url(path));
    if (!response.ok) {
      let detail = `${response.status}`;
      try {
        detail =
          ((await response.json()) as { detail?: string }).detail ?? detail;
      } catch {
        // not JSON
      }
      throw new Error(detail);
    }
    return (await response.json()) as T;
  }

  private remember(api: ApiTrack): Track {
    const track = toTrack(api);
    this.tracks.set(track.id, track);
    return track;
  }

  private get s(): RouteDJSession {
    if (!this.session) throw new Error("The engine session is not loaded yet");
    return this.session;
  }

  private timestamp(): string {
    this.eventIndex += 1;
    return new Date().toISOString();
  }

  private async recommend(track: Track): Promise<CandidateTrack[]> {
    const nexts = await this.get<ApiNext[]>(
      `/api/tracks/${encodeURIComponent(track.id)}/next?k=${NEXT_K}`,
    );
    nexts.forEach((n) => this.remember(n.track));
    return slotCandidates(track, nexts);
  }

  /** The current song's own position, whichever clock the player runs. */
  private currentPosition(): number {
    const s = this.s;
    const reading = this.player.reading();
    if (!reading) return s.playback.positionSeconds;
    if (reading.key === s.currentTrack.id) return reading.position;
    if (this.carry && reading.key === this.carry.aKey) {
      return Math.max(0, bPositionAt(reading.position, this.carry.timing));
    }
    return s.playback.positionSeconds;
  }

  /** What the UI is shown: the song's duration once B has taken over (see the header). */
  private reportedPosition(): number {
    const s = this.s;
    const duration = s.currentTrack.durationSeconds;
    const reading = this.player.reading();
    if (
      this.prepared &&
      this.player.playing() &&
      reading?.key === s.currentTrack.id &&
      reading.position >= flipTime(this.prepared.timing)
    ) {
      return duration;
    }
    return Math.min(this.currentPosition(), duration);
  }

  private playback(): PlaybackState {
    const s = this.s;
    s.playback.positionSeconds = this.reportedPosition();
    return clone(s.playback);
  }

  private transitionFor(position: number): PlayerTransition | null {
    const p = this.prepared;
    if (!p || p.nextId !== this.s.queue[0]?.track.id) return null;
    if (position >= p.timing.aUntil - 0.05) return null;
    return { timing: p.timing, segmentUrl: p.segmentUrl, nextUrl: p.nextUrl };
  }

  /** Schedule a freshly prepared transition into what is playing now. */
  private async attach(): Promise<void> {
    const p = this.prepared;
    const s = this.s;
    const reading = this.player.reading();
    if (!p || !reading || !this.player.playing()) return;
    const transition = {
      timing: p.timing,
      segmentUrl: p.segmentUrl,
      nextUrl: p.nextUrl,
    };
    const current = s.currentTrack.id;
    if (reading.key === current) {
      if (reading.position < p.timing.aUntil - 0.3) {
        await this.player.start(
          current,
          this.audioUrl(current),
          reading.position,
          transition,
        );
      }
    } else if (this.carry && reading.key === this.carry.aKey) {
      // Still on the previous song's clock: take over when its B part starts.
      const t = this.carry.timing;
      const at =
        this.player.contextTimeOf(t.aUntil + t.segmentLength) ?? undefined;
      await this.player.start(
        current,
        this.audioUrl(current),
        t.bFrom,
        transition,
        at,
      );
    }
  }

  // ------------------------------------------------------------------ session

  async getInitialSession(): Promise<RouteDJSession> {
    const all = (await this.get<ApiTrack[]>("/api/tracks?limit=2000")).map(
      (t) => this.remember(t),
    );
    if (all.length === 0) throw new Error("The engine has no analyzed tracks");
    let current = all.find((t) => t.id === this.startTrackId);
    let candidates: CandidateTrack[] = [];
    for (let attempt = 0; attempt < 4; attempt += 1) {
      current = current ?? all[Math.floor(this.random() * all.length)];
      candidates = await this.recommend(current);
      if (candidates.length >= 8 || this.startTrackId) break;
      current = undefined;
    }
    this.player.pause();
    this.prepared = null;
    this.carry = null;
    this.session = {
      history: [],
      currentTrack: current as Track,
      queue: [],
      candidates,
      playback: {
        status: "paused",
        positionSeconds: 0,
        volume: 0.72,
        routeMode: this.session?.playback.routeMode ?? "Focus",
      },
      transition: {
        status: "idle",
        message: "Queue a track to prepare the route",
      },
    };
    return clone(this.session);
  }

  async reset(): Promise<RouteDJSession> {
    return this.getInitialSession();
  }

  async getRecommendations(currentTrackId: string): Promise<CandidateTrack[]> {
    const track =
      this.tracks.get(currentTrackId) ??
      this.remember(await this.get<ApiTrack>(`/api/tracks/${currentTrackId}`));
    const candidates = await this.recommend(track);
    if (this.s.currentTrack.id === currentTrackId)
      this.s.candidates = candidates;
    return clone(candidates);
  }

  async searchLibrary(query: string): Promise<Track[]> {
    const q = encodeURIComponent(query.trim());
    const found = await this.get<ApiTrack[]>(`/api/tracks?q=${q}&limit=50`);
    return clone(found.map((t) => this.remember(t)));
  }

  // ------------------------------------------------------------------ queue

  private queueChanged(firstBefore: string | undefined) {
    if (this.s.queue[0]?.track.id !== firstBefore) {
      this.prepared = null;
      if (this.s.queue.length > 0)
        void this.prepareNextTrack().catch(() => undefined);
      else this.s.transition = { status: "idle" };
    }
  }

  async queueTrack(
    trackId: string,
    source: "recommendation" | "library" | "wildcard" = "recommendation",
  ): Promise<QueueMutationResult> {
    const s = this.s;
    if (
      s.currentTrack.id === trackId ||
      s.queue.some((i) => i.track.id === trackId)
    ) {
      return {
        queue: clone(s.queue),
        added: false,
        message: "That track is already on this route",
      };
    }
    const track =
      this.tracks.get(trackId) ??
      this.remember(await this.get<ApiTrack>(`/api/tracks/${trackId}`));
    s.queue.push({
      id: `queue-${trackId}-${this.eventIndex + 1}`,
      track,
      addedAt: this.timestamp(),
      source,
    });
    return {
      queue: clone(s.queue),
      added: true,
      message: `${track.title} added next`,
    };
  }

  async removeQueuedTrack(trackId: string): Promise<QueueMutationResult> {
    const s = this.s;
    const first = s.queue[0]?.track.id;
    const before = s.queue.length;
    s.queue = s.queue.filter((item) => item.track.id !== trackId);
    this.queueChanged(first);
    return {
      queue: clone(s.queue),
      added: false,
      message:
        before === s.queue.length
          ? "Track was not in the queue"
          : "Track removed from the route",
    };
  }

  async reorderQueuedTrack(
    trackId: string,
    direction: "earlier" | "later",
  ): Promise<QueueMutationResult> {
    const s = this.s;
    const first = s.queue[0]?.track.id;
    const index = s.queue.findIndex((item) => item.track.id === trackId);
    const target = direction === "earlier" ? index - 1 : index + 1;
    if (index < 0 || target < 0 || target >= s.queue.length) {
      return {
        queue: clone(s.queue),
        added: false,
        message: "Track is already at the route edge",
      };
    }
    [s.queue[index], s.queue[target]] = [s.queue[target], s.queue[index]];
    this.queueChanged(first);
    return {
      queue: clone(s.queue),
      added: false,
      message: "Queued route reordered",
    };
  }

  async selectWildcard(): Promise<CandidateTrack> {
    const exploratory = [...this.s.candidates]
      .filter((c) => c.direction.includes("exploratory"))
      .sort(
        (a, b) =>
          b.explorationScore - a.explorationScore ||
          a.label.localeCompare(b.label),
      );
    const pick = exploratory[0] ?? this.s.candidates[0];
    if (!pick) throw new Error("No candidates to pick from");
    return clone(pick);
  }

  // ------------------------------------------------------------------ transitions

  async prepareNextTrack(): Promise<TransitionPreparationState> {
    const s = this.s;
    const next = s.queue[0];
    if (!next) {
      s.transition = {
        status: "idle",
        message: "Queue a track to prepare the route",
      };
      return clone(s.transition);
    }
    const a = s.currentTrack.id;
    s.transition = {
      status: "preparing",
      trackId: next.track.id,
      message: "Rendering the transition",
    };
    try {
      const after = this.currentPosition().toFixed(2);
      const t = await this.get<ApiTransition>(
        `/api/transition?a=${encodeURIComponent(a)}&b=${encodeURIComponent(next.track.id)}&after_s=${after}`,
      );
      const prepared: Prepared = {
        aKey: a,
        nextId: next.track.id,
        timing: {
          aUntil: t.render.a_until_s,
          segmentLength: t.render.segment_s,
          bDownbeatInSegment: -t.render.start_s,
          bFrom: t.render.b_from_s,
        },
        segmentUrl: this.url(t.segment_url),
        nextUrl: this.url(t.b_url),
      };
      await Promise.all([
        this.player.load(prepared.segmentUrl),
        this.player.load(prepared.nextUrl),
      ]);
      if (s.currentTrack.id !== a || s.queue[0]?.track.id !== next.track.id) {
        return clone(s.transition); // the route moved on while this was rendering
      }
      this.prepared = prepared;
      await this.attach();
      // Warm the engine's next-song list for B while A plays.
      void this.get(
        `/api/tracks/${encodeURIComponent(next.track.id)}/next?k=${NEXT_K}`,
      ).catch(() => undefined);
      s.transition = {
        status: "ready",
        trackId: next.track.id,
        message: `${MOVE_NAMES[t.plan.move] ?? t.plan.move} at ${formatTime(t.plan.exit.time_s)}`,
      };
    } catch (error) {
      this.prepared = null;
      s.transition = {
        status: "error",
        trackId: next.track.id,
        message:
          error instanceof Error
            ? error.message
            : "The transition could not be prepared",
      };
    }
    return clone(s.transition);
  }

  async advanceToNextTrack(): Promise<RouteDJSession> {
    const s = this.s;
    const next = s.queue.shift();
    if (!next) {
      this.player.pause();
      s.playback.status = "paused";
      return clone(s);
    }
    const previous = s.currentTrack;
    const prepared =
      this.prepared?.nextId === next.track.id ? this.prepared : null;
    const reading = this.player.reading();
    this.carry = null;
    if (this.player.playing()) {
      if (prepared && reading?.key === previous.id) {
        if (reading.position < flipTime(prepared.timing) - 0.05) {
          // Next pressed early: jump into the rendered segment now.
          await this.player.start(
            previous.id,
            this.audioUrl(previous.id),
            Math.max(reading.position, prepared.timing.aUntil),
            {
              timing: prepared.timing,
              segmentUrl: prepared.segmentUrl,
              nextUrl: prepared.nextUrl,
            },
          );
        }
        this.carry = prepared;
      } else {
        await this.player.start(
          next.track.id,
          this.audioUrl(next.track.id),
          0,
          null,
        );
      }
    } else {
      this.player.pause();
      s.playback.positionSeconds = 0;
    }
    this.prepared = null;
    s.history.push({
      id: `history-${previous.id}-${this.eventIndex + 1}`,
      track: previous,
      playedAt: this.timestamp(),
    });
    s.currentTrack = next.track;
    s.playback.positionSeconds = this.player.playing()
      ? this.currentPosition()
      : 0;
    s.candidates = await this.recommend(next.track);
    if (s.queue.length > 0) await this.prepareNextTrack();
    else s.transition = { status: "idle" };
    s.playback.positionSeconds = this.player.playing()
      ? this.reportedPosition()
      : 0;
    return clone(s);
  }

  async returnToPreviousTrack(): Promise<RouteDJSession> {
    const s = this.s;
    const previous = s.history.pop();
    if (!previous) return clone(s);
    s.queue.unshift({
      id: `queue-${s.currentTrack.id}-${this.eventIndex + 1}`,
      track: s.currentTrack,
      addedAt: this.timestamp(),
      source: "recommendation",
    });
    this.prepared = null;
    this.carry = null;
    const wasPlaying = this.player.playing();
    s.currentTrack = previous.track;
    s.playback.positionSeconds = 0;
    if (wasPlaying)
      await this.player.start(
        previous.track.id,
        this.audioUrl(previous.track.id),
        0,
        null,
      );
    else this.player.pause();
    s.candidates = await this.recommend(previous.track);
    await this.prepareNextTrack();
    return clone(s);
  }

  // ------------------------------------------------------------------ playback

  async play(): Promise<PlaybackState> {
    const s = this.s;
    const position = this.currentPosition();
    const id = s.currentTrack.id;
    this.carry = null;
    await this.player.start(
      id,
      this.audioUrl(id),
      position,
      this.transitionFor(position),
    );
    s.playback.status = "playing";
    return this.playback();
  }

  async pause(): Promise<PlaybackState> {
    const s = this.s;
    s.playback.positionSeconds = Math.min(
      this.currentPosition(),
      s.currentTrack.durationSeconds,
    );
    this.player.pause();
    this.carry = null;
    s.playback.status = "paused";
    return clone(s.playback);
  }

  async seek(positionSeconds: number): Promise<PlaybackState> {
    const s = this.s;
    const target = Math.max(
      0,
      Math.min(positionSeconds, s.currentTrack.durationSeconds),
    );
    if (!this.player.playing()) {
      s.playback.positionSeconds = target;
      return clone(s.playback);
    }
    const near = (position: number) =>
      Math.abs(target - position) <= TICK_TOLERANCE_S;
    if (near(this.currentPosition()) || near(this.reportedPosition())) {
      return this.playback(); // a clock tick from the controller
    }
    const id = s.currentTrack.id;
    this.carry = null;
    await this.player.start(
      id,
      this.audioUrl(id),
      target,
      this.transitionFor(target),
    );
    return this.playback();
  }

  async setVolume(volume: number): Promise<PlaybackState> {
    const s = this.s;
    s.playback.volume = Math.max(0, Math.min(volume, 1));
    this.player.setVolume(s.playback.volume);
    return clone(s.playback);
  }

  async setRouteMode(routeMode: RouteMode): Promise<PlaybackState> {
    this.s.playback.routeMode = routeMode;
    return clone(this.s.playback);
  }
}
