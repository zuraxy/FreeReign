import { describe, expect, it } from "vitest";
import { runSimulation, summarize } from "@/lib/song-ranking/simulation";

// A quick version runs in every `npm run verify`. The full run (20 seeds,
// 60 songs, 60 to 2,400 votes; about 10 s) prints the table recorded in
// Experiments.md:
//   SONG_RANK_SIM=full npx vitest run tests/song-ranking-simulation.test.ts
const full = process.env.SONG_RANK_SIM === "full";

describe("song ranker simulation", () => {
  it(
    "beats win rate on chosen pairs and keeps honest intervals",
    () => {
      const { rows, eloOrderSpearman } = runSimulation(
        full ? {} : { seeds: [1, 2, 3], checkpoints: [1200] },
      );
      const table = summarize(rows);
      if (full) {
        console.table(table);
        console.log(
          "Elo forward vs reversed, rank correlation:",
          eloOrderSpearman.toFixed(3),
        );
      }
      const at = (method: string) =>
        table.filter((r) => r.method === method).at(-1)!;
      const bt = at("BT + prior, chosen pairs");
      const wrChosen = at("Win rate, chosen pairs");
      expect(bt.top10).toBeGreaterThanOrEqual(wrChosen.top10);
      expect(bt.spearman).toBeGreaterThan(wrChosen.spearman);
      expect(bt.scoreCoverage!).toBeGreaterThan(0.85);
      expect(bt.rankCoverage!).toBeGreaterThan(0.9);
    },
    full ? 120_000 : 30_000,
  );
});
