/**
 * Gapless playback of A → rendered segment → B (D5, ENG-007), as pure math so it can be
 * tested without Web Audio. Times: positions are seconds in A's own clock (A's original audio);
 * `when` and `until` are AudioContext times.
 *
 * The engine renders only the transition: A's original plays up to `aUntil`, then the segment,
 * then B's original from `bFrom`. B's entry downbeat sounds `bDownbeatInSegment` seconds into
 * the segment; that is when the route moves on to B.
 */
export interface TransitionTiming {
  aUntil: number;
  segmentLength: number;
  bDownbeatInSegment: number;
  bFrom: number;
}

export interface ScheduledPart {
  part: "a" | "segment" | "b";
  when: number;
  offset: number;
  until?: number;
}

/** What to start, and when, to play from `position` (A's clock) at context time `now`. */
export function scheduleFrom(
  position: number,
  now: number,
  timing: TransitionTiming | null,
): ScheduledPart[] {
  if (!timing) return [{ part: "a", when: now, offset: position }];
  const { aUntil, segmentLength, bFrom } = timing;
  const parts: ScheduledPart[] = [];
  let t = now;
  if (position < aUntil) {
    const until = now + (aUntil - position);
    parts.push({ part: "a", when: now, offset: position, until });
    t = until;
  }
  const intoSegment = Math.max(0, position - aUntil);
  if (intoSegment < segmentLength) {
    parts.push({ part: "segment", when: t, offset: intoSegment });
    parts.push({
      part: "b",
      when: t + (segmentLength - intoSegment),
      offset: bFrom,
    });
  } else {
    parts.push({
      part: "b",
      when: t,
      offset: bFrom + (intoSegment - segmentLength),
    });
  }
  return parts;
}

/** A's clock position at which B takes over (its entry downbeat sounds). */
export function flipTime(timing: TransitionTiming): number {
  return timing.aUntil + timing.bDownbeatInSegment;
}

/** B's own position, given A's clock position after the flip (no tempo ramp in rule-1). */
export function bPositionAt(
  aPosition: number,
  timing: TransitionTiming,
): number {
  return timing.bFrom + (aPosition - timing.aUntil - timing.segmentLength);
}
