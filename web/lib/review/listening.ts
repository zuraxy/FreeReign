/**
 * What was really played (WEB-12). Fed with the audio element's position a few times a second,
 * it reports stretches that ran on continuously and could be heard. A seek, a stall, a pause or
 * silence ends a stretch; jumping to the end is not listening.
 */
export interface Tick {
  arm: string;
  at_ms: number;
  now_ms: number;
  audible: boolean; // playing, not muted, volume above zero
}

export interface Stretch {
  arm: string;
  start_ms: number;
  end_ms: number;
  wall_ms: number;
  starts: boolean; // the first stretch since the listener pressed play
}

const REPORT_EVERY_MS = 5000;
const SHORTEST_MS = 100;

export class ListeningTracker {
  private open: { first: Tick; last: Tick } | null = null;
  private starts = true;

  constructor(private readonly report: (stretch: Stretch) => void) {}

  /** The listener pressed play: the next stretch counts as a new play. */
  pressedPlay() {
    this.flush();
    this.starts = true;
  }

  tick(tick: Tick) {
    if (!tick.audible) return this.flush();
    const last = this.open?.last;
    if (last) {
      const moved = tick.at_ms - last.at_ms;
      const passed = tick.now_ms - last.now_ms;
      const ranOn =
        tick.arm === last.arm && moved >= 0 && moved <= passed * 1.1 + 150;
      if (!ranOn) this.flush();
    }
    if (!this.open) {
      this.open = { first: tick, last: tick };
      return;
    }
    this.open.last = tick;
    if (tick.now_ms - this.open.first.now_ms >= REPORT_EVERY_MS) {
      this.flush();
      this.open = { first: tick, last: tick };
    }
  }

  flush() {
    const stretch = this.open;
    this.open = null;
    if (!stretch) return;
    const { first, last } = stretch;
    if (last.at_ms - first.at_ms < SHORTEST_MS) return;
    this.report({
      arm: first.arm,
      start_ms: Math.round(first.at_ms),
      end_ms: Math.round(last.at_ms),
      wall_ms: Math.round(last.now_ms - first.now_ms),
      starts: this.starts,
    });
    this.starts = false;
  }
}
