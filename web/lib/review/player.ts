/**
 * Plays one version at a time. All versions are lined up on the same moment, so switching keeps
 * the time: you hear the same point of the transition in the other version.
 */
import { ListeningTracker, type Stretch } from "@/lib/review/listening";

const TICK_MS = 200;
const LOOP_AROUND_MS = 6000;

export interface PlayerView {
  active: string | null;
  playing: boolean;
  position_ms: number;
  loop: boolean;
  broken: string[]; // versions whose audio failed to load
}

interface Options {
  clips: { arm: string; url: string }[];
  durationMs: number;
  eventMs: number;
  start: { active: string | null; position_ms: number };
  onChange: (view: PlayerView) => void;
  onStretch: (stretch: Stretch) => void;
  onRest: (arm: string, atMs: number) => void; // where playback was left
  createAudio?: () => HTMLAudioElement;
  /** Load each clip whole first. Then seeking works on a server that can't send parts of a file. */
  whole?: boolean;
}

export class ReviewPlayer {
  view: PlayerView;
  private readonly audio = new Map<string, HTMLAudioElement>();
  private readonly tracker: ListeningTracker;
  private timer: ReturnType<typeof setInterval> | null = null;
  private readonly ready = new Map<string, Promise<void>>();
  private readonly local: string[] = []; // blob addresses to give back
  private turn = 0; // only the latest request to play may sound

  constructor(private readonly options: Options) {
    this.tracker = new ListeningTracker((stretch) => {
      options.onStretch(stretch);
      options.onRest(stretch.arm, stretch.end_ms);
    });
    this.view = {
      ...options.start,
      playing: false,
      loop: false,
      broken: [],
    };
    for (const { arm, url } of options.clips) {
      const audio = options.createAudio?.() ?? new Audio();
      audio.preload = "auto";
      if (options.whole) this.ready.set(arm, this.loadWhole(audio, url));
      else audio.src = url;
      audio.addEventListener("error", () => {
        if (!audio.getAttribute("src")) return;
        if (audio.src.startsWith("blob:")) {
          audio.src = url; // this page may not play blobs
          return;
        }
        this.update({
          broken: [...new Set([...this.view.broken, arm])],
          ...(this.view.active === arm ? { playing: false } : {}),
        });
      });
      audio.addEventListener("ended", () => {
        if (this.view.active === arm) this.stopped(options.durationMs);
      });
      audio.addEventListener("pause", () => {
        // Paused from outside, e.g. by a headset button
        if (this.view.active === arm && this.view.playing && !audio.ended) {
          this.pause();
        }
      });
      this.audio.set(arm, audio);
    }
  }

  async play(arm: string, fromMs = this.view.position_ms) {
    const audio = this.audio.get(arm);
    if (!audio) return;
    const turn = (this.turn += 1);
    this.tracker.pressedPlay();
    const atEnd = fromMs >= this.options.durationMs - 100;
    const from = atEnd ? 0 : Math.max(0, fromMs);
    this.update({ active: arm, playing: true, position_ms: from });
    for (const other of this.audio.values()) {
      if (other !== audio) other.pause();
    }
    const ready = this.ready.get(arm);
    if (ready) {
      await ready;
      if (turn !== this.turn) return;
    }
    // The listener may have moved on while the clip was loading
    audio.currentTime = (ready ? this.view.position_ms : from) / 1000;
    try {
      await audio.play();
      if (turn !== this.turn) return;
      this.timer ??= setInterval(() => this.tick(), TICK_MS);
    } catch {
      if (turn === this.turn) this.update({ playing: false });
    }
  }

  pause() {
    this.turn += 1;
    const audio = this.view.active && this.audio.get(this.view.active);
    if (!audio || !this.view.playing) return;
    this.tick();
    this.update({ playing: false });
    audio.pause();
    this.stopped(audio.currentTime * 1000);
  }

  toggle(arm: string | null = this.view.active) {
    if (!arm) return;
    if (this.view.playing && this.view.active === arm) this.pause();
    else void this.play(arm);
  }

  seek(toMs: number) {
    const to = Math.min(Math.max(0, toMs), this.options.durationMs);
    this.tick();
    this.tracker.flush();
    this.update({ position_ms: to });
    const audio = this.view.active && this.audio.get(this.view.active);
    if (audio) {
      audio.currentTime = to / 1000;
      if (!this.view.playing) this.options.onRest(this.view.active!, to);
    }
  }

  setLoop(loop: boolean) {
    this.update({ loop });
  }

  /** The same for every version, so none sounds better for being louder. */
  setVolume(volume: number) {
    for (const audio of this.audio.values()) audio.volume = volume;
  }

  /** The page is going away: report what was played so far. */
  flush() {
    this.tracker.flush();
  }

  dispose() {
    this.turn += 1;
    this.tracker.flush();
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
    for (const audio of this.audio.values()) {
      audio.pause();
      audio.removeAttribute("src");
      audio.load();
    }
    this.audio.clear();
    for (const url of this.local) URL.revokeObjectURL(url);
  }

  private async loadWhole(audio: HTMLAudioElement, url: string) {
    let src = url;
    try {
      const reply = await fetch(url);
      if (!reply.ok) throw new Error(String(reply.status));
      const clip = await reply.blob();
      if (![...this.audio.values()].includes(audio)) return; // gone already
      src = URL.createObjectURL(clip);
      this.local.push(src);
    } catch {
      // then the browser streams it, as before
    }
    if ([...this.audio.values()].includes(audio)) audio.src = src;
  }

  private tick() {
    const arm = this.view.active;
    const audio = arm && this.audio.get(arm);
    if (!arm || !audio || !this.view.playing) return;
    const at = audio.currentTime * 1000;
    this.tracker.tick({
      arm,
      at_ms: Math.min(at, this.options.durationMs),
      now_ms: performance.now(),
      audible:
        !audio.paused && !audio.seeking && !audio.muted && audio.volume > 0,
    });
    this.update({ position_ms: at });
    const { eventMs, durationMs } = this.options;
    if (this.view.loop && at > eventMs + LOOP_AROUND_MS) {
      const start = Math.max(0, eventMs - LOOP_AROUND_MS);
      if (at < durationMs) audio.currentTime = start / 1000;
    }
  }

  private stopped(atMs: number) {
    this.tracker.flush();
    if (this.timer) clearInterval(this.timer);
    this.timer = null;
    this.update({ playing: false, position_ms: atMs });
    if (this.view.active) this.options.onRest(this.view.active, atMs);
  }

  private update(change: Partial<PlayerView>) {
    this.view = { ...this.view, ...change };
    this.options.onChange(this.view);
  }
}
