// Simulation harness for the song ranker: songs with known true scores,
// simulated voters, and four ways to rank them. Pure functions, no I/O.
// Used by tests/song-ranking-simulation.test.ts; run the full table with
// SONG_RANK_SIM=full (see notes/research/2026-12-17-song-poller.md).

import { choosePair, fit, type Outcome, type Vote } from "./ranker";

/** Seeded uniform RNG (mulberry32), so runs are reproducible. */
export function rngFrom(seed: number): () => number {
  let a = seed >>> 0;
  return () => {
    a = (a + 0x6d2b79f5) >>> 0;
    let t = a;
    t = Math.imul(t ^ (t >>> 15), t | 1);
    t ^= t + Math.imul(t ^ (t >>> 7), t | 61);
    return ((t ^ (t >>> 14)) >>> 0) / 4294967296;
  };
}

const normal = (rng: () => number) =>
  Math.sqrt(-2 * Math.log(1 - rng())) * Math.cos(2 * Math.PI * rng());
const gumbel = (rng: () => number) =>
  -Math.log(-Math.log(1 - rng() * 0.999999999 + 1e-12));

/**
 * One simulated vote. The voter perceives q = s + Gumbel noise, so
 * P(left wins) = σ(sL − sR + leftBias). On close calls (|qL − qR| < 0.6) a
 * third of voters press Both good / Both bad instead, against a bar at 0.5.
 */
export function simulateVote(
  s: number[],
  L: number,
  R: number,
  rng: () => number,
  leftBias = 0.2,
): Outcome {
  const qL = s[L] + leftBias + gumbel(rng);
  const qR = s[R] + gumbel(rng);
  if (Math.abs(qL - qR) < 0.6 && rng() < 1 / 3) {
    if (Math.min(qL, qR) > 0.5) return "both_good";
    if (Math.max(qL, qR) < 0.5) return "both_bad";
  }
  return qL > qR ? "left" : "right";
}

export function ranksOf(values: number[]): number[] {
  const order = values
    .map((v, i) => [v, i] as [number, number])
    .sort((a, b) => b[0] - a[0]);
  const r = new Array<number>(values.length);
  order.forEach(([, i], k) => (r[i] = k + 1));
  return r;
}

export function spearman(a: number[], b: number[]): number {
  const ra = ranksOf(a);
  const rb = ranksOf(b);
  const n = a.length;
  let d2 = 0;
  for (let i = 0; i < n; i++) d2 += (ra[i] - rb[i]) ** 2;
  return 1 - (6 * d2) / (n * (n * n - 1));
}

/** Share of the true top k that appear in the estimate's top k. */
export function topKOverlap(est: number[], truth: number[], k = 10): number {
  const topSet = (v: number[]) => {
    const r = ranksOf(v);
    return new Set(r.flatMap((rank, i) => (rank <= k ? [i] : [])));
  };
  const a = topSet(est);
  const b = topSet(truth);
  let hit = 0;
  for (const i of a) if (b.has(i)) hit++;
  return hit / k;
}

export function winRate(ids: string[], votes: Vote[]): number[] {
  const idx = new Map(ids.map((id, i) => [id, i] as [string, number]));
  const w = new Array<number>(ids.length).fill(0);
  const g = new Array<number>(ids.length).fill(0);
  for (const v of votes) {
    const L = idx.get(v.left);
    const R = idx.get(v.right);
    if (L === undefined || R === undefined) continue;
    const yL = v.outcome === "left" ? 1 : v.outcome === "right" ? 0 : 0.5;
    w[L] += yL;
    w[R] += 1 - yL;
    g[L]++;
    g[R]++;
  }
  return w.map((x, i) => (g[i] ? x / g[i] : 0.5));
}

export function onlineElo(ids: string[], votes: Vote[], K = 32): number[] {
  const idx = new Map(ids.map((id, i) => [id, i] as [string, number]));
  const r = new Array<number>(ids.length).fill(1000);
  for (const v of votes) {
    const L = idx.get(v.left);
    const R = idx.get(v.right);
    if (L === undefined || R === undefined) continue;
    const eL = 1 / (1 + 10 ** ((r[R] - r[L]) / 400));
    const yL = v.outcome === "left" ? 1 : v.outcome === "right" ? 0 : 0.5;
    r[L] += K * (yL - eL);
    r[R] -= K * (yL - eL);
  }
  return r;
}

export type Method =
  | "Win rate"
  | "Online Elo"
  | "Win rate, chosen pairs"
  | "BT + prior, random pairs"
  | "BT + prior, chosen pairs";

export interface SimulationRow {
  method: Method;
  votes: number;
  spearman: number;
  /** True top-10 songs found in the method's top 10, as a share (0–1). */
  top10: number;
  /** Bradley-Terry only: share of true ranks inside the shown rank range. */
  rankCoverage?: number;
  /** Bradley-Terry only: share of centered true scores inside the 95% interval. */
  scoreCoverage?: number;
  /** Bradley-Terry only: mean (worst − best) rank. */
  rangeWidth?: number;
}

export interface SimulationOptions {
  seeds?: number[];
  songs?: number;
  checkpoints?: number[];
  refitEvery?: number;
}

/** Run every method on every seed; returns one row per seed × checkpoint × method. */
export function runSimulation(opts: SimulationOptions = {}): {
  rows: SimulationRow[];
  eloOrderSpearman: number;
} {
  const seeds = opts.seeds ?? Array.from({ length: 20 }, (_, i) => i + 1);
  const N = opts.songs ?? 60;
  const checkpoints = opts.checkpoints ?? [60, 150, 300, 600, 1200, 2400];
  const refitEvery = opts.refitEvery ?? 25;
  const total = Math.max(...checkpoints);
  const rows: SimulationRow[] = [];
  let eloOrder = 0;

  for (const seed of seeds) {
    const rng = rngFrom(seed);
    const s = Array.from({ length: N }, () => normal(rng));
    const ids = s.map((_, i) => `song${i}`);
    const index = new Map(ids.map((id, i) => [id, i] as [string, number]));
    const truthRank = ranksOf(s);

    const randomVotes: Vote[] = [];
    const pairRng = rngFrom(1000 + seed);
    const voteRng = rngFrom(2000 + seed);
    while (randomVotes.length < total) {
      const L = Math.floor(pairRng() * N);
      let R = Math.floor(pairRng() * (N - 1));
      if (R >= L) R++;
      randomVotes.push({
        left: ids[L],
        right: ids[R],
        outcome: simulateVote(s, L, R, voteRng),
      });
    }

    const chosenVotes: Vote[] = [];
    const chooseRng = rngFrom(3000 + seed);
    const chosenVoteRng = rngFrom(4000 + seed);
    let current = fit(ids, []);
    while (chosenVotes.length < total) {
      if (chosenVotes.length % refitEvery === 0)
        current = fit(ids, chosenVotes);
      const p = choosePair(current, chooseRng);
      const L = index.get(p.left) as number;
      const R = index.get(p.right) as number;
      chosenVotes.push({
        left: p.left,
        right: p.right,
        outcome: simulateVote(s, L, R, chosenVoteRng),
      });
    }

    for (const T of checkpoints) {
      const rv = randomVotes.slice(0, T);
      const cv = chosenVotes.slice(0, T);
      const simple: [Method, number[]][] = [
        ["Win rate", winRate(ids, rv)],
        ["Online Elo", onlineElo(ids, rv)],
        ["Win rate, chosen pairs", winRate(ids, cv)],
      ];
      for (const [method, est] of simple)
        rows.push({
          method,
          votes: T,
          spearman: spearman(est, s),
          top10: topKOverlap(est, s),
        });
      const bt: [Method, Vote[]][] = [
        ["BT + prior, random pairs", rv],
        ["BT + prior, chosen pairs", cv],
      ];
      for (const [method, vs] of bt) {
        const f = fit(ids, vs);
        const rs = ids.map((id) => f.byId.get(id)!);
        const score = rs.map((r) => r.score);
        const meanEst = score.reduce((a, b) => a + b, 0) / N;
        const meanTrue = s.reduce((a, b) => a + b, 0) / N;
        let covered = 0;
        let width = 0;
        let scoreCov = 0;
        rs.forEach((r, i) => {
          if (r.bestRank <= truthRank[i] && truthRank[i] <= r.worstRank)
            covered++;
          width += (r.worstRank - r.bestRank) / N;
          if (Math.abs(r.score - meanEst - (s[i] - meanTrue)) <= 1.96 * r.se)
            scoreCov++;
        });
        rows.push({
          method,
          votes: T,
          spearman: spearman(score, s),
          top10: topKOverlap(
            rs.map((r) => r.lo),
            s,
          ),
          rankCoverage: covered / N,
          scoreCoverage: scoreCov / N,
          rangeWidth: width,
        });
      }
    }
    const fwd = onlineElo(ids, randomVotes);
    const rev = onlineElo(ids, [...randomVotes].reverse());
    eloOrder += spearman(fwd, rev) / seeds.length;
  }
  return { rows, eloOrderSpearman: eloOrder };
}

/** Average rows over seeds, one row per method × checkpoint. */
export function summarize(rows: SimulationRow[]): SimulationRow[] {
  const groups = new Map<string, SimulationRow[]>();
  for (const r of rows) {
    const k = `${r.method}@${r.votes}`;
    groups.set(k, [...(groups.get(k) ?? []), r]);
  }
  const mean = (xs: (number | undefined)[]) => {
    const vals = xs.filter((x): x is number => x !== undefined);
    return vals.length
      ? +(vals.reduce((a, b) => a + b, 0) / vals.length).toFixed(3)
      : undefined;
  };
  return [...groups.values()].map((g) => ({
    method: g[0].method,
    votes: g[0].votes,
    spearman: mean(g.map((r) => r.spearman)) as number,
    top10: mean(g.map((r) => r.top10)) as number,
    rankCoverage: mean(g.map((r) => r.rankCoverage)),
    scoreCoverage: mean(g.map((r) => r.scoreCoverage)),
    rangeWidth: mean(g.map((r) => r.rangeWidth)),
  }));
}
