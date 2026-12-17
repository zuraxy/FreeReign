import { describe, expect, it } from "vitest";
import {
  choosePair,
  fit,
  pairKey,
  sigmoid,
  type Vote,
} from "@/lib/song-ranking";
import { rngFrom, simulateVote } from "@/lib/song-ranking/simulation";

// Each test names the Lean theorem (proofs/song-ranking/SongRank.lean) or the
// design rule (notes/research/2026-12-17-song-poller.md) it checks in code.

const pool = (n: number) => Array.from({ length: n }, (_, i) => `s${i}`);

describe("song ranker", () => {
  it("gives complementary win chances (bt_complement)", () => {
    for (const x of [-3, -0.4, 0, 0.7, 5])
      expect(sigmoid(x) + sigmoid(-x)).toBeCloseTo(1, 12);
  });

  it("keeps one vote from deciding the ranking (cold start)", () => {
    const f = fit(
      ["A", "B", "C"],
      [{ left: "A", right: "B", outcome: "left" }],
    );
    const [a, b, c] = ["A", "B", "C"].map((id) => f.byId.get(id)!);
    expect(a.score).toBeGreaterThan(c.score);
    expect(c.score).toBeCloseTo(0, 9);
    expect(b.score).toBeLessThan(c.score);
    for (const r of [a, b, c]) {
      expect(r.bestRank).toBe(1);
      expect(r.worstRank).toBe(3);
      expect(r.provisional).toBe(true);
    }
  });

  it("keeps an unbeaten song's score finite and under τ² (map_one_win_bounded)", () => {
    for (const tau of [0.5, 1, 2]) {
      const f = fit(["A", "B"], [{ left: "A", right: "B", outcome: "left" }], {
        tau,
        positionBias: false,
      });
      const a = f.byId.get("A")!.score;
      expect(Number.isFinite(a)).toBe(true);
      expect(a).toBeGreaterThan(0);
      expect(a).toBeLessThan(tau * tau);
    }
  });

  it("ranks a 19–1 song above a 1–0 song", () => {
    const v: Vote[] = [{ left: "X", right: "P0", outcome: "left" }];
    for (let i = 0; i < 20; i++)
      v.push({
        left: "Y",
        right: `P${i % 5}`,
        outcome: i === 0 ? "right" : "left",
      });
    for (let i = 0; i < 40; i++)
      v.push({
        left: `P${i % 5}`,
        right: `P${(i + 1) % 5}`,
        outcome: i % 2 ? "left" : "right",
      });
    const f = fit(["X", "Y", "P0", "P1", "P2", "P3", "P4"], v);
    const order = f.ratings.map((r) => r.id);
    expect(order[0]).toBe("Y");
    expect(order.indexOf("X")).toBeGreaterThan(order.indexOf("Y"));
    expect(f.byId.get("Y")!.score).toBeGreaterThan(f.byId.get("X")!.score);
  });

  it("gives the same scores for any vote order (bt_input_order_invariant)", () => {
    const ids = pool(8);
    const rng = rngFrom(5);
    const truth = ids.map(() => rng() * 2 - 1);
    const votes: Vote[] = [];
    for (let k = 0; k < 200; k++) {
      const a = Math.floor(rng() * 8);
      const b = (a + 1 + Math.floor(rng() * 7)) % 8;
      votes.push({
        left: ids[a],
        right: ids[b],
        outcome: simulateVote(truth, a, b, rng),
      });
    }
    const f1 = fit(ids, votes);
    const f2 = fit(ids, [...votes].reverse());
    for (const id of ids)
      expect(f1.byId.get(id)!.score).toBeCloseTo(f2.byId.get(id)!.score, 8);
  });

  it("forms well-ordered rank ranges and separates clear gaps (best_le_worst, separated_ranks_strict)", () => {
    const ids = pool(6);
    const votes: Vote[] = [];
    // s0 beats everyone; s5 loses to everyone 90% of the time. Sides
    // alternate: with s0 always on the left, the left-side bias term would
    // absorb its wins, which is why real pairs randomize sides.
    const add = (winner: string, loser: string, flip: boolean) =>
      votes.push(
        flip
          ? { left: loser, right: winner, outcome: "right" }
          : { left: winner, right: loser, outcome: "left" },
      );
    for (let rep = 0; rep < 30; rep++)
      for (let j = 1; j < 6; j++) {
        add("s0", ids[j], rep % 2 === 0);
        if (rep % 10 === 0) add("s5", ids[j], rep % 4 === 0);
        else add(ids[j], "s5", rep % 2 === 1);
      }
    const f = fit(ids, votes);
    for (const r of f.ratings) {
      expect(r.bestRank).toBeGreaterThanOrEqual(1);
      expect(r.bestRank).toBeLessThanOrEqual(r.worstRank);
      expect(r.worstRank).toBeLessThanOrEqual(ids.length);
    }
    const top = f.byId.get("s0")!;
    const bottom = f.byId.get("s5")!;
    expect(top.lo).toBeGreaterThan(bottom.hi);
    expect(top.bestRank).toBeLessThan(bottom.bestRank);
    expect(top.worstRank).toBeLessThan(ids.length);
  });

  it("moves both songs with Both good / Both bad (the party bar)", () => {
    const good: Vote[] = Array.from({ length: 10 }, () => ({
      left: "A",
      right: "B",
      outcome: "both_good" as const,
    }));
    const bad: Vote[] = good.map((v) => ({
      ...v,
      outcome: "both_bad" as const,
    }));
    const fg = fit(["A", "B"], good);
    const fb = fit(["A", "B"], bad);
    expect(fg.byId.get("A")!.score).toBeGreaterThan(0);
    expect(fg.byId.get("B")!.score).toBeGreaterThan(0);
    expect(fb.byId.get("A")!.score).toBeLessThan(0);
    expect(fb.byId.get("B")!.score).toBeLessThan(0);
  });

  it("recovers a left-side bias from votes", () => {
    const ids = pool(10);
    const rng = rngFrom(11);
    const truth = ids.map(() => 0);
    const votes: Vote[] = [];
    for (let k = 0; k < 3000; k++) {
      const a = Math.floor(rng() * 10);
      const b = (a + 1 + Math.floor(rng() * 9)) % 10;
      votes.push({
        left: ids[a],
        right: ids[b],
        outcome: simulateVote(truth, a, b, rng, 0.4),
      });
    }
    const f = fit(ids, votes);
    expect(f.leftBias).toBeGreaterThan(0.25);
    expect(f.leftBias).toBeLessThan(0.55);
  });

  it("ignores votes for unknown songs and self-pairs", () => {
    const f = fit(
      ["A", "B"],
      [
        { left: "A", right: "Z", outcome: "left" },
        { left: "A", right: "A", outcome: "left" },
      ],
    );
    expect(f.byId.get("A")!.score).toBeCloseTo(0, 9);
    expect(f.byId.get("A")!.nVotes).toBe(0);
  });

  it("chooses valid pairs, skips seen ones and favors uncertain songs", () => {
    const ids = pool(6);
    // s0–s4 have many votes among themselves; s5 is brand new.
    const votes: Vote[] = [];
    for (let rep = 0; rep < 40; rep++)
      for (let a = 0; a < 5; a++)
        votes.push({
          left: ids[a],
          right: ids[(a + 1) % 5],
          outcome: rep % 2 ? "left" : "right",
        });
    const f = fit(ids, votes);
    const rng = rngFrom(3);
    const seen = new Set([pairKey("s5", "s0")]);
    let withNew = 0;
    for (let k = 0; k < 400; k++) {
      const p = choosePair(f, rng, { seen, explore: 0 });
      expect(p.left).not.toBe(p.right);
      expect(ids).toContain(p.left);
      expect(pairKey(p.left, p.right)).not.toBe(pairKey("s5", "s0"));
      expect(p.pairProb).toBeGreaterThan(0);
      if (p.left === "s5" || p.right === "s5") withNew++;
    }
    expect(withNew / 400).toBeGreaterThan(0.5);
  });
});
