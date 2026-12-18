import { describe, expect, it } from "vitest";
import {
  flipTime,
  scheduleFrom,
  type TransitionTiming,
} from "@/lib/music-engine/api/timeline";

// A plays to 200 s, then a 6 s segment whose B downbeat is 2 s in, then B from 30 s.
const timing: TransitionTiming = {
  aUntil: 200,
  segmentLength: 6,
  bDownbeatInSegment: 2,
  bFrom: 30,
};

describe("scheduleFrom (ENG-007 gapless playback)", () => {
  it("plays A, then the segment, then B, back to back", () => {
    const plan = scheduleFrom(150, 10, timing);
    expect(plan).toEqual([
      { part: "a", when: 10, offset: 150, until: 60 },
      { part: "segment", when: 60, offset: 0 },
      { part: "b", when: 66, offset: 30 },
    ]);
  });

  it("starts inside the segment when resumed there", () => {
    expect(scheduleFrom(203, 5, timing)).toEqual([
      { part: "segment", when: 5, offset: 3 },
      { part: "b", when: 8, offset: 30 },
    ]);
  });

  it("goes straight to B past the segment", () => {
    expect(scheduleFrom(210, 5, timing)).toEqual([
      { part: "b", when: 5, offset: 34 },
    ]);
  });

  it("plays only A without a transition", () => {
    expect(scheduleFrom(12, 1, null)).toEqual([
      { part: "a", when: 1, offset: 12 },
    ]);
  });
});

describe("flipTime", () => {
  it("is when B's downbeat sounds, in A's clock", () => {
    expect(flipTime(timing)).toBe(202);
  });
});
