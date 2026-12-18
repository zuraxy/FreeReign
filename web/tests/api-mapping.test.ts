import { describe, expect, it } from "vitest";
import {
  slotCandidates,
  toTrack,
  type ApiNext,
  type ApiTrack,
} from "@/lib/music-engine/api/mapping";

const apiTrack = (id: string, over: Partial<ApiTrack> = {}): ApiTrack => ({
  id,
  title: `Song ${id}`,
  artist: "Artist",
  album: "Album",
  duration_s: 200.4,
  bpm: 124,
  camelot: "8A",
  key_confidence: 0.1,
  lufs: -8,
  energy: 50,
  scene: "international",
  mixed_language: false,
  ...over,
});

const next = (id: string, score: number, energy: number): ApiNext => ({
  track: apiTrack(id, { energy, camelot: "9A", bpm: 126 }),
  plan: {
    plan_id: `p${id}`,
    move: "echo_out",
    score,
    why: `Echo out into ${id}.`,
    components: { tempo: 0.8, key: 0.85, phrase: 1 },
    bpm_gap_pct: 1.6,
    tempo_fold: 1,
    camelot_distance: 1,
    energy_delta_db: 2,
    exit_s: 180,
    entry_s: 0.4,
  },
});

describe("toTrack", () => {
  it("maps engine fields onto the UI's Track", () => {
    const track = toTrack(
      apiTrack("x", { scene: "opm", mixed_language: true }),
    );
    expect(track).toMatchObject({
      id: "x",
      title: "Song x",
      durationSeconds: 200.4,
      bpm: 124,
      camelotKey: "8A",
      energy: 50,
      genre: "OPM",
      mood: "Mixed language",
    });
    expect(track.artwork.from).toMatch(/^hsl\(/);
    expect(toTrack(apiTrack("x")).artwork).toEqual(track.artwork); // stable per id
  });
});

describe("slotCandidates", () => {
  const current = toTrack(apiTrack("now"));
  const nexts = Array.from({ length: 12 }, (_, i) =>
    next(`t${i}`, 0.95 - i * 0.02, 20 + i * 6),
  );

  it("fills the eight compass slots with distinct plan-gated tracks", () => {
    const slots = slotCandidates(current, nexts);
    expect(slots.map((c) => c.label)).toEqual([
      "A",
      "B",
      "C",
      "D",
      "E",
      "F",
      "G",
      "H",
    ]);
    expect(new Set(slots.map((c) => c.track.id)).size).toBe(8);
    const a = slots[0];
    expect(a.direction).toBe("higher-energy");
    expect(a.energyDelta).toBeGreaterThan(0);
    expect(a.explanation).toMatch(/^Echo out into/);
    expect(a.metrics.map((m) => m.label)).toEqual(["Key", "BPM"]);
    expect(a.metrics[0].detail).toBe("8A → 9A");
    expect(a.metrics[1].detail).toBe("+1.6%");
  });

  it("shows fewer slots when fewer tracks have a plan", () => {
    expect(slotCandidates(current, nexts.slice(0, 3))).toHaveLength(3);
  });
});
