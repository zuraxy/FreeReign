// Song ranker for the party song poller: Bradley-Terry with a Gaussian prior,
// a fixed "party bar", a left-side bias term, Laplace intervals, interval-based
// rank ranges and information-driven pair selection. Pure TypeScript, no
// dependencies, no I/O.
//
// Method, evidence and how to wire it up:
// notes/research/2026-12-17-song-poller.md. Proofs: proofs/song-ranking/.

export type Outcome = "left" | "right" | "both_good" | "both_bad";

export interface Vote {
  left: string;
  right: string;
  outcome: Outcome;
  /** For time decay or 1 / pair probability. Default 1. */
  weight?: number;
}

export interface FitOptions {
  /** Prior SD of song scores in logit units. Default 1. */
  tau?: number;
  /** Weight of the bar votes from both_good / both_bad. Default 0.5. */
  beta?: number;
  /** Interval half-width in standard errors. Default 1.96. */
  z?: number;
  /** Fit a left-side bonus h. Default true. */
  positionBias?: boolean;
  /** SE above which a song is provisional. Default 0.5. */
  provisionalSe?: number;
  /** Fewer votes than this and a song is provisional. Default 5. */
  provisionalVotes?: number;
}

export interface Rating {
  id: string;
  /** Logit scale; the party bar is 0. */
  score: number;
  se: number;
  lo: number;
  hi: number;
  /** Elo-like display score: 1000 + 400/ln(10) × score. */
  points: number;
  /** Chance of beating the party bar (an average party song), σ(score). */
  beatsBarChance: number;
  bestRank: number;
  worstRank: number;
  nVotes: number;
  provisional: boolean;
  /** lo > 0: confidently above the party bar. */
  partyWorthy: boolean;
}

export interface Fit {
  /** Sorted by lo, highest first: the display order. */
  ratings: Rating[];
  byId: Map<string, Rating>;
  leftBias: number;
  iterations: number;
}

export const POINTS_PER_LOGIT = 400 / Math.LN10;

export const sigmoid = (x: number): number =>
  x >= 0 ? 1 / (1 + Math.exp(-x)) : Math.exp(x) / (1 + Math.exp(x));

const logSigmoid = (x: number): number =>
  x >= 0 ? -Math.log1p(Math.exp(-x)) : x - Math.log1p(Math.exp(x));

/** Order-free key for a pair of song IDs. */
export const pairKey = (a: string, b: string): string =>
  a < b ? `${a}|${b}` : `${b}|${a}`;

// One internal comparison: song a vs song b (b = -1 means the bar, fixed at 0).
// y = result for a (1 win, 0.5 tie, 0 loss). side = +1 if a was on the left,
// 0 if position does not apply (bar comparisons).
interface Comparison {
  a: number;
  b: number;
  y: number;
  w: number;
  side: number;
}

function encode(
  votes: Vote[],
  index: Map<string, number>,
  beta: number,
): Comparison[] {
  const out: Comparison[] = [];
  for (const v of votes) {
    const L = index.get(v.left);
    const R = index.get(v.right);
    if (L === undefined || R === undefined || L === R) continue;
    const w = v.weight ?? 1;
    if (v.outcome === "left") out.push({ a: L, b: R, y: 1, w, side: 1 });
    else if (v.outcome === "right") out.push({ a: L, b: R, y: 0, w, side: 1 });
    else {
      out.push({ a: L, b: R, y: 0.5, w, side: 1 });
      const y = v.outcome === "both_good" ? 1 : 0;
      if (beta > 0) {
        out.push({ a: L, b: -1, y, w: w * beta, side: 0 });
        out.push({ a: R, b: -1, y, w: w * beta, side: 0 });
      }
    }
  }
  return out;
}

// Cholesky factor of a symmetric positive definite matrix (row-major, n × n).
function cholesky(A: Float64Array, n: number): Float64Array {
  const L = new Float64Array(n * n);
  for (let i = 0; i < n; i++) {
    for (let j = 0; j <= i; j++) {
      let s = A[i * n + j];
      for (let k = 0; k < j; k++) s -= L[i * n + k] * L[j * n + k];
      if (i === j) {
        if (s <= 0) throw new Error("matrix not positive definite");
        L[i * n + i] = Math.sqrt(s);
      } else L[i * n + j] = s / L[j * n + j];
    }
  }
  return L;
}

function cholSolve(L: Float64Array, n: number, b: Float64Array): Float64Array {
  const y = new Float64Array(n);
  for (let i = 0; i < n; i++) {
    let s = b[i];
    for (let k = 0; k < i; k++) s -= L[i * n + k] * y[k];
    y[i] = s / L[i * n + i];
  }
  const x = new Float64Array(n);
  for (let i = n - 1; i >= 0; i--) {
    let s = y[i];
    for (let k = i + 1; k < n; k++) s -= L[k * n + i] * x[k];
    x[i] = s / L[i * n + i];
  }
  return x;
}

/**
 * Fit scores for `songIds` from `votes`. Votes naming unknown songs, or the
 * same song twice, are ignored. Dense Newton: about 0.1 s for 300 songs and
 * 4 s for 1,000 (measured 17 Dec 2026), so run it off the request path.
 */
export function fit(
  songIds: string[],
  votes: Vote[],
  opts: FitOptions = {},
): Fit {
  const tau = opts.tau ?? 1;
  const beta = opts.beta ?? 0.5;
  const z = opts.z ?? 1.96;
  const useBias = opts.positionBias ?? true;
  const n = songIds.length;
  const index = new Map(songIds.map((id, i) => [id, i] as [string, number]));
  const cmps = encode(votes, index, beta);
  const nVotes = new Array<number>(n).fill(0);
  for (const v of votes) {
    const L = index.get(v.left);
    const R = index.get(v.right);
    if (L !== undefined && R !== undefined && L !== R) {
      nVotes[L]++;
      nVotes[R]++;
    }
  }

  // Parameters: n song scores, then h (left bias, prior N(0, 1)).
  const m = n + 1;
  const theta = new Float64Array(m);
  const lam = 1 / (tau * tau);

  const objective = (t: Float64Array): number => {
    let f = 0;
    for (const c of cmps) {
      const d =
        t[c.a] - (c.b >= 0 ? t[c.b] : 0) + (useBias ? c.side * t[n] : 0);
      f += c.w * (c.y * logSigmoid(d) + (1 - c.y) * logSigmoid(-d));
    }
    for (let i = 0; i < n; i++) f -= 0.5 * lam * t[i] * t[i];
    f -= 0.5 * t[n] * t[n];
    return f;
  };

  // Gradient g and negative Hessian A (positive definite thanks to the prior).
  const derivs = (t: Float64Array) => {
    const g = new Float64Array(m);
    const A = new Float64Array(m * m);
    for (const c of cmps) {
      const s = useBias ? c.side : 0;
      const d = t[c.a] - (c.b >= 0 ? t[c.b] : 0) + s * t[n];
      const p = sigmoid(d);
      const r = c.w * (c.y - p);
      const q = c.w * p * (1 - p);
      const idx: number[] = [c.a];
      const coef: number[] = [1];
      if (c.b >= 0) {
        idx.push(c.b);
        coef.push(-1);
      }
      if (s !== 0) {
        idx.push(n);
        coef.push(s);
      }
      for (let u = 0; u < idx.length; u++) {
        g[idx[u]] += r * coef[u];
        for (let v = 0; v < idx.length; v++)
          A[idx[u] * m + idx[v]] += q * coef[u] * coef[v];
      }
    }
    for (let i = 0; i < n; i++) {
      g[i] -= lam * t[i];
      A[i * m + i] += lam;
    }
    g[n] -= t[n];
    A[n * m + n] += 1;
    if (!useBias) {
      g[n] = 0;
      for (let i = 0; i < m; i++) {
        A[i * m + n] = 0;
        A[n * m + i] = 0;
      }
      A[n * m + n] = 1;
    }
    return { g, A };
  };

  // Damped Newton ascent. The objective is strictly concave, so this converges
  // to its unique maximizer.
  let iterations = 0;
  let f = objective(theta);
  const next = new Float64Array(m);
  for (; iterations < 100; iterations++) {
    const { g, A } = derivs(theta);
    const step = cholSolve(cholesky(A, m), m, g);
    let t = 1;
    let fNext = -Infinity;
    while (t > 1e-8) {
      for (let i = 0; i < m; i++) next[i] = theta[i] + t * step[i];
      fNext = objective(next);
      if (fNext >= f - 1e-12) break;
      t /= 2;
    }
    theta.set(next);
    let moved = 0;
    for (let i = 0; i < m; i++) moved = Math.max(moved, Math.abs(step[i]) * t);
    f = fNext;
    if (moved < 1e-9) break;
  }

  // Laplace approximation: covariance = inverse of the negative Hessian.
  const { A } = derivs(theta);
  const L = cholesky(A, m);
  const se = new Float64Array(n);
  const e = new Float64Array(m);
  for (let i = 0; i < n; i++) {
    e.fill(0);
    e[i] = 1;
    se[i] = Math.sqrt(cholSolve(L, m, e)[i]);
  }

  const lo = Array.from({ length: n }, (_, i) => theta[i] - z * se[i]);
  const hi = Array.from({ length: n }, (_, i) => theta[i] + z * se[i]);
  const ratings: Rating[] = songIds.map((id, i) => {
    let above = 0;
    let below = 0;
    for (let j = 0; j < n; j++) {
      if (lo[j] > hi[i]) above++;
      if (hi[j] < lo[i]) below++;
    }
    return {
      id,
      score: theta[i],
      se: se[i],
      lo: lo[i],
      hi: hi[i],
      points: 1000 + POINTS_PER_LOGIT * theta[i],
      beatsBarChance: sigmoid(theta[i]),
      bestRank: 1 + above,
      worstRank: n - below,
      nVotes: nVotes[i],
      provisional:
        se[i] > (opts.provisionalSe ?? 0.5) ||
        nVotes[i] < (opts.provisionalVotes ?? 5),
      partyWorthy: lo[i] > 0,
    };
  });
  const byId = new Map(ratings.map((r) => [r.id, r] as [string, Rating]));
  ratings.sort((a, b) => b.lo - a.lo);
  return { ratings, byId, leftBias: useBias ? theta[n] : 0, iterations };
}

export interface PairChoice {
  left: string;
  right: string;
  /** Approximate chance this pair was chosen; store it with the vote. */
  pairProb: number;
  explored: boolean;
}

export interface PairOptions {
  /** Share of rounds that pick a uniformly random pair. Default 0.15. */
  explore?: number;
  /** Opponents are sampled from the best K by information. Default 5. */
  topK?: number;
  /** Pair keys (see pairKey) this voter already judged. */
  seen?: Set<string>;
}

/** Pick the next pair to show. rng() returns a uniform number in [0, 1). */
export function choosePair(
  fitResult: Fit,
  rng: () => number,
  opts: PairOptions = {},
): PairChoice {
  const songs = Array.from(fitResult.byId.values());
  const n = songs.length;
  if (n < 2) throw new Error("need at least two songs");
  const explore = opts.explore ?? 0.15;
  const topK = opts.topK ?? 5;
  const seen = opts.seen ?? new Set<string>();
  const orient = (
    a: Rating,
    b: Rating,
    pairProb: number,
    explored: boolean,
  ): PairChoice =>
    rng() < 0.5
      ? { left: a.id, right: b.id, pairProb, explored }
      : { left: b.id, right: a.id, pairProb, explored };

  if (rng() < explore) {
    for (let tries = 0; tries < 20; tries++) {
      const i = Math.floor(rng() * n);
      let j = Math.floor(rng() * (n - 1));
      if (j >= i) j++;
      if (!seen.has(pairKey(songs[i].id, songs[j].id)) || tries === 19)
        return orient(songs[i], songs[j], (explore * 2) / (n * (n - 1)), true);
    }
  }

  // First song: probability proportional to its variance.
  const varSum = songs.reduce((s, r) => s + r.se * r.se, 0);
  let u = rng() * varSum;
  let first = songs[n - 1];
  for (const r of songs) {
    u -= r.se * r.se;
    if (u <= 0) {
      first = r;
      break;
    }
  }

  // Opponent: information gain p(1 − p) × (var_i + var_j), from the top K.
  const candidates = songs
    .filter((r) => r.id !== first.id && !seen.has(pairKey(first.id, r.id)))
    .map((r) => {
      const p = sigmoid(first.score - r.score);
      return { r, gain: p * (1 - p) * (first.se * first.se + r.se * r.se) };
    })
    .sort((a, b) => b.gain - a.gain)
    .slice(0, topK);
  if (candidates.length === 0) {
    const other = songs.find((r) => r.id !== first.id) as Rating;
    return orient(first, other, 0, false);
  }
  const gainSum = candidates.reduce((s, c) => s + c.gain, 0);
  let v = rng() * gainSum;
  let pick = candidates[candidates.length - 1];
  for (const c of candidates) {
    v -= c.gain;
    if (v <= 0) {
      pick = c;
      break;
    }
  }
  const pFirst = (first.se * first.se) / varSum;
  return orient(
    first,
    pick.r,
    (1 - explore) * pFirst * (pick.gain / gainSum),
    false,
  );
}
