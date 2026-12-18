/** Entry of the listening pack's page (`npm run build:pack`): the Arena with files for an engine. */
import { createRoot } from "react-dom/client";
import { PackApp } from "@/components/review/PackApp";
import { readPackFile } from "@/lib/review/packFiles";
import type { Pack, PackResult } from "@/lib/review/PackReviewClient";
import "@/app/globals.css";

const load = () => readPackFile<Pack>("pack.json");
const readResult = (duelId: string) =>
  readPackFile<PackResult>(`results/${encodeURIComponent(duelId)}.json`);

createRoot(document.getElementById("root")!).render(
  <PackApp load={load} readResult={readResult} />,
);
