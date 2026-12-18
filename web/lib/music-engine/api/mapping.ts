/**
 * Engine API JSON → the UI's `Track` and `CandidateTrack` (ENG-007). The contract in
 * `types.ts` is unchanged; fields the engine doesn't have yet are filled plainly:
 * - `genre` shows the route scene (International / OPM, ENG-025), `mood` the language label.
 * - `energy` is the engine's 0-100 rank of the track's level in the selection (a placeholder).
 * - `artwork` is a colour pair derived from the track ID, so it is stable.
 *
 * Compass slots: until the Move-first compass (D11, ENG-012) exists, the eight slots are
 * filled the way the mock fills them, from the engine's plan-gated next songs: each slot takes
 * the unused song that ranks best for its direction (energy up/down × safer/exploratory),
 * with "overall" = the plan's score.
 */
import type {
  CandidateLabel,
  CandidateTrack,
  CompatibilityTone,
  MatchMetric,
  Track,
} from "@/lib/music-engine/types";
import { CANDIDATE_LABELS, DIRECTION_BY_LABEL } from "@/lib/route-dj/constants";

export interface ApiTrack {
  id: string;
  title: string;
  artist: string;
  album: string;
  duration_s: number;
  bpm: number;
  camelot: string;
  key_confidence: number;
  lufs: number | null;
  energy: number;
  scene: "international" | "opm";
  mixed_language: boolean;
}

export interface ApiPlanSummary {
  plan_id: string;
  move: string;
  score: number;
  why: string;
  components: Record<string, number>;
  bpm_gap_pct: number;
  tempo_fold: number;
  camelot_distance: number;
  energy_delta_db: number;
  exit_s: number;
  entry_s: number;
}

export interface ApiNext {
  track: ApiTrack;
  plan: ApiPlanSummary;
}

export interface ApiTransition {
  plan: {
    plan_id: string;
    move: string;
    why: string;
    exit: { bar: number; time_s: number };
    entry: { bar: number; time_s: number };
  };
  render: {
    a_until_s: number;
    b_from_s: number;
    segment_s: number;
    start_s: number;
    b_gain_db: number;
  };
  a: ApiTrack;
  b: ApiTrack;
  a_url: string;
  b_url: string;
  segment_url: string;
}

const hash = (text: string): number => {
  let h = 2166136261;
  for (let i = 0; i < text.length; i += 1) {
    h ^= text.charCodeAt(i);
    h = Math.imul(h, 16777619);
  }
  return h >>> 0;
};

export function toTrack(api: ApiTrack): Track {
  const hue = hash(api.id) % 360;
  return {
    id: api.id,
    title: api.title,
    artist: api.artist,
    album: api.album,
    artwork: {
      from: `hsl(${hue} 70% 45%)`,
      to: `hsl(${(hue + 40) % 360} 75% 25%)`,
      accent: `hsl(${(hue + 180) % 360} 85% 65%)`,
    },
    durationSeconds: api.duration_s,
    bpm: api.bpm,
    camelotKey: api.camelot,
    genre: api.scene === "opm" ? "OPM" : "International",
    mood: api.mixed_language ? "Mixed language" : "One language",
    energy: api.energy,
  };
}

const toneForScore = (score: number): CompatibilityTone => {
  if (score >= 85) return "close";
  if (score >= 70) return "moderate";
  if (score >= 52) return "noticeable";
  return "far";
};

const metric = (
  label: MatchMetric["label"],
  value: number,
  detail: string,
): MatchMetric => ({ label, value, tone: toneForScore(value), detail });

interface SlotScore {
  overall: number;
  exploration: number;
  energyDelta: number;
}

const slotRank = (label: CandidateLabel, s: SlotScore): number => {
  switch (label) {
    case "A":
      return s.energyDelta * 4 + s.overall;
    case "B":
      return s.energyDelta * 2 + s.exploration * 2;
    case "C":
      return s.exploration * 3 - Math.abs(s.energyDelta);
    case "D":
      return -s.energyDelta * 2 + s.exploration * 2;
    case "E":
      return -s.energyDelta * 4 + s.overall;
    case "F":
      return -s.energyDelta * 2 + s.overall * 2;
    case "G":
      return s.overall * 3 - Math.abs(s.energyDelta);
    case "H":
      return s.energyDelta * 2 + s.overall * 2;
  }
};

const tempoDetail = (plan: ApiPlanSummary): string => {
  const gap = `${plan.bpm_gap_pct >= 0 ? "+" : ""}${plan.bpm_gap_pct.toFixed(1)}%`;
  if (plan.tempo_fold === 2) return `${gap} at half time`;
  if (plan.tempo_fold === 0.5) return `${gap} at double time`;
  return gap;
};

export function slotCandidates(
  current: Track,
  nexts: ApiNext[],
): CandidateTrack[] {
  const scored = nexts.map((n) => {
    const overall = Math.round(n.plan.score * 100);
    return {
      next: n,
      score: {
        overall,
        exploration: 100 - overall,
        energyDelta: n.track.energy - current.energy,
      },
    };
  });
  const unused = new Set(scored.map((s) => s.next.track.id));
  const slots: CandidateTrack[] = [];
  for (const label of CANDIDATE_LABELS) {
    const best = scored
      .filter((s) => unused.has(s.next.track.id))
      .sort(
        (x, y) =>
          slotRank(label, y.score) - slotRank(label, x.score) ||
          x.next.track.title.localeCompare(y.next.track.title),
      )[0];
    if (!best) break;
    unused.delete(best.next.track.id);
    const { track: apiTrack, plan } = best.next;
    const track = toTrack(apiTrack);
    slots.push({
      track,
      label,
      direction: DIRECTION_BY_LABEL[label],
      metrics: [
        metric(
          "Key",
          Math.round((plan.components.key ?? 0) * 100),
          `${current.camelotKey} → ${track.camelotKey}`,
        ),
        metric(
          "BPM",
          Math.round((plan.components.tempo ?? 0) * 100),
          tempoDetail(plan),
        ),
      ],
      overallCompatibility: best.score.overall,
      explorationScore: best.score.exploration,
      energyDelta: best.score.energyDelta,
      explanation: plan.why,
    });
  }
  return slots;
}
