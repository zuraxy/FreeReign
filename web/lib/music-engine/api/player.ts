/**
 * Web Audio playback for the API-backed engine (ENG-007, D5): A's original, the rendered
 * segment and B's original, scheduled back to back on the AudioContext clock, so there is no
 * gap and no overlap at either splice.
 *
 * `start()` swaps what plays at a given context time: everything scheduled before stops at
 * that time and the new parts start then, so a re-schedule (seek, a transition prepared while
 * a song plays) is sample-accurate. Positions are reported in the clock of the track the last
 * `start()` was for ("A's clock" in timeline.ts), with the track's key.
 */
import {
  scheduleFrom,
  type TransitionTiming,
} from "@/lib/music-engine/api/timeline";

export interface PlayerTransition {
  timing: TransitionTiming;
  segmentUrl: string;
  nextUrl: string;
}

export interface ClockReading {
  key: string;
  position: number;
}

export interface RoutePlayer {
  /** Fetch and decode (cached). Returns the duration in seconds. */
  load(url: string): Promise<number>;
  start(
    key: string,
    url: string,
    position: number,
    transition: PlayerTransition | null,
    at?: number,
  ): Promise<void>;
  /** Context time at which a given position of the running clock sounds. */
  contextTimeOf(position: number): number | null;
  pause(): ClockReading | null;
  reading(): ClockReading | null;
  playing(): boolean;
  setVolume(volume: number): void;
}

interface Clock {
  key: string;
  anchorCtx: number;
  anchorPos: number;
}

const SWAP_LEAD_S = 0.08; // schedule swaps slightly ahead, so they happen on time
const PENDING_S = 0.25; // a swap this close counts as the current clock
const CACHE_SIZE = 6;

export class WebAudioRoutePlayer implements RoutePlayer {
  private ctx: AudioContext | null = null;
  private gain: GainNode | null = null;
  private volume = 0.72;
  private readonly buffers = new Map<string, Promise<AudioBuffer>>();
  private nodes: AudioBufferSourceNode[] = [];
  private clocks: Clock[] = [];
  private paused: ClockReading | null = null;

  constructor(
    private readonly fetcher: typeof fetch = fetch.bind(globalThis),
  ) {}

  private context(): AudioContext {
    if (!this.ctx) {
      this.ctx = new AudioContext({ latencyHint: "playback" });
      this.gain = this.ctx.createGain();
      this.gain.gain.value = this.volume;
      this.gain.connect(this.ctx.destination);
    }
    return this.ctx;
  }

  private buffer(url: string): Promise<AudioBuffer> {
    let hit = this.buffers.get(url);
    if (!hit) {
      hit = this.fetcher(url)
        .then((response) => {
          if (!response.ok) throw new Error(`audio ${response.status}`);
          return response.arrayBuffer();
        })
        .then((data) => this.context().decodeAudioData(data));
      hit.catch(() => this.buffers.delete(url));
      this.buffers.set(url, hit);
      while (this.buffers.size > CACHE_SIZE) {
        const oldest = this.buffers.keys().next().value as string;
        this.buffers.delete(oldest);
      }
    } else {
      this.buffers.delete(url);
      this.buffers.set(url, hit);
    }
    return hit;
  }

  async load(url: string): Promise<number> {
    return (await this.buffer(url)).duration;
  }

  async start(
    key: string,
    url: string,
    position: number,
    transition: PlayerTransition | null,
    at?: number,
  ): Promise<void> {
    const ctx = this.context();
    if (ctx.state === "suspended") await ctx.resume();
    const [main, segment, next] = await Promise.all([
      this.buffer(url),
      transition ? this.buffer(transition.segmentUrl) : null,
      transition ? this.buffer(transition.nextUrl) : null,
    ]);
    const when = Math.max(at ?? 0, ctx.currentTime + SWAP_LEAD_S);
    const startPos = at === undefined ? position : position + (when - at);
    for (const node of this.nodes) {
      try {
        node.stop(when);
      } catch {
        // already stopped
      }
    }
    const started: AudioBufferSourceNode[] = [];
    const parts = scheduleFrom(startPos, when, transition?.timing ?? null);
    for (const part of parts) {
      const buffer =
        part.part === "a" ? main : part.part === "segment" ? segment : next;
      if (!buffer) continue;
      const node = ctx.createBufferSource();
      node.buffer = buffer;
      node.connect(this.gain as GainNode);
      node.onended = () => {
        node.disconnect();
        this.nodes = this.nodes.filter((n) => n !== node);
      };
      node.start(part.when, Math.min(part.offset, buffer.duration));
      if (part.until !== undefined) node.stop(part.until);
      started.push(node);
    }
    this.nodes = [
      ...this.nodes.filter((n) => !started.includes(n)),
      ...started,
    ];
    const now = ctx.currentTime;
    this.clocks = [
      ...this.clocks.filter((c) => c.anchorCtx <= now).slice(-1),
      { key, anchorCtx: when, anchorPos: startPos },
    ];
    this.paused = null;
    window.setTimeout(() => this.forget(), (when - now + 1) * 1000);
  }

  /** Drop nodes that can no longer sound (keeps the list short). */
  private forget() {
    if (!this.ctx) return;
    const latest = this.clocks[this.clocks.length - 1];
    if (latest && latest.anchorCtx <= this.ctx.currentTime) {
      this.clocks = [latest];
    }
  }

  private clockAt(t: number): Clock | null {
    // A swap due within the scheduling lead counts as done: a seek reports where playback
    // is going, not where it was 80 ms before. A swap further ahead (taking over from a
    // transition's B part) waits for its time.
    let found: Clock | null = null;
    for (const clock of this.clocks) {
      if (clock.anchorCtx <= t + PENDING_S || !found) found = clock;
    }
    return found;
  }

  reading(): ClockReading | null {
    if (this.paused) return this.paused;
    if (!this.ctx) return null;
    const t = this.ctx.currentTime;
    const clock = this.clockAt(t);
    if (!clock) return null;
    return {
      key: clock.key,
      position: Math.max(0, clock.anchorPos + (t - clock.anchorCtx)),
    };
  }

  contextTimeOf(position: number): number | null {
    const latest = this.clocks[this.clocks.length - 1];
    if (!latest || this.paused) return null;
    return latest.anchorCtx + (position - latest.anchorPos);
  }

  pause(): ClockReading | null {
    const reading = this.reading();
    for (const node of this.nodes) {
      try {
        node.stop();
      } catch {
        // already stopped
      }
    }
    this.nodes = [];
    this.clocks = [];
    this.paused = reading;
    return reading;
  }

  playing(): boolean {
    return this.nodes.length > 0 && !this.paused;
  }

  setVolume(volume: number) {
    this.volume = volume;
    if (this.gain) this.gain.gain.value = volume;
  }
}
