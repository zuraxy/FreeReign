import { ArrowRightLeft, Repeat } from "lucide-react";
import styles from "@/components/review/arena.module.css";

export const STEP_MS = 5000;
const FLAT = Array.from({ length: 120 }, () => 0);

export const clock = (ms: number) => {
  const s = Math.floor(Math.max(0, ms) / 1000);
  return `${Math.floor(s / 60)}:${String(s % 60).padStart(2, "0")}`;
};

interface WaveProps {
  name: string;
  heights: number[];
  durationMs: number;
  /** Where the change is. It is the same for both versions, so it tells them nothing. */
  requiredMs: [number, number];
  positionMs: number;
  loop: boolean;
  onSeek: (ms: number) => void;
  onToggle: () => void;
}

/** The waveform, and the seek bar: press or drag anywhere on it. */
export function Wave({
  name,
  heights,
  durationMs,
  requiredMs: [lo, hi],
  positionMs,
  loop,
  onSeek,
  onToggle,
}: WaveProps) {
  const bars = heights.length ? heights : FLAT;
  const low = Math.min(...bars);
  const at = (ms: number) => `${(100 * ms) / durationMs}%`;
  const change = { left: at(lo), width: at(hi - lo) };
  return (
    <div className={styles.wave}>
      <div className={styles.region} style={change} />
      <div className={styles.bars} aria-hidden="true">
        {bars.map((height, i) => (
          <i
            key={i}
            data-on={(i / bars.length) * durationMs < positionMs || undefined}
            // Steady music is loud all along: stretch the top of the range so changes show
            style={{
              height: `${8 + (92 * (height - low * 0.8)) / (100 - low * 0.8)}%`,
            }}
          />
        ))}
      </div>
      <input
        type="range"
        className={styles.seek}
        min={0}
        max={durationMs}
        step={10}
        value={positionMs}
        aria-label={`Time in ${name}`}
        aria-valuetext={clock(positionMs)}
        onChange={(event) => onSeek(Number(event.target.value))}
        onKeyDown={(event) => {
          if (event.ctrlKey || event.metaKey || event.altKey) return;
          if (event.key === "ArrowLeft") onSeek(positionMs - STEP_MS);
          else if (event.key === "ArrowRight") onSeek(positionMs + STEP_MS);
          else if (event.key === " ") onToggle();
          else return;
          event.preventDefault();
          event.stopPropagation(); // the page has the same keys, for the version that plays
        }}
      />
      <div className={styles.jump} style={change}>
        <button
          type="button"
          aria-label={`Go to the transition, ${name}`}
          title="Go to the transition"
          onClick={() => onSeek(lo)}
        >
          {loop ? <Repeat size={20} /> : <ArrowRightLeft size={20} />}
        </button>
      </div>
    </div>
  );
}
