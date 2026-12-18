import styles from "@/components/review/review.module.css";

interface TimeStripProps {
  durationMs: number;
  eventMs: number;
  requiredMs: [number, number];
  played: [number, number][];
  marks?: { id: string; at_ms: number }[];
  positionMs: number | null;
}

/** Where a version was really heard, along the time all versions share. */
export function TimeStrip({
  durationMs,
  eventMs,
  requiredMs: [lo, hi],
  played,
  marks = [],
  positionMs,
}: TimeStripProps) {
  const at = (ms: number) => `${(100 * ms) / durationMs}%`;
  return (
    <div className={styles.strip} aria-hidden="true">
      <div
        className={styles.stripRequired}
        style={{ left: at(lo), width: at(hi - lo) }}
      />
      {played.map(([from, to]) => (
        <div
          key={from}
          className={styles.stripHeard}
          style={{ left: at(from), width: at(to - from) }}
        />
      ))}
      <div className={styles.stripEvent} style={{ left: at(eventMs) }} />
      {marks.map((mark) => (
        <i
          key={mark.id}
          className={styles.stripMark}
          style={{ left: at(mark.at_ms) }}
        />
      ))}
      {positionMs !== null && (
        <div className={styles.stripNow} style={{ left: at(positionMs) }} />
      )}
    </div>
  );
}
