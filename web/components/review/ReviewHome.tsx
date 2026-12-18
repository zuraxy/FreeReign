import type {
  Comparison,
  ReviewClient,
  ReviewStatus,
} from "@/lib/review/types";
import { Cover } from "@/components/review/Cover";
import { NewPair } from "@/components/review/NewPair";
import styles from "@/components/review/review.module.css";

const STATUS: Record<ReviewStatus, string> = {
  new: "Not started",
  draft: "In progress",
  skipped: "Skipped",
  submitted_blank: "Finished without marks",
  completed: "Finished",
};
const FINISHED: ReviewStatus[] = ["skipped", "submitted_blank", "completed"];
const GROUPS = [
  {
    mode: "versions" as const,
    title: "Three mixes of the same songs",
    about: "Three ways to get from one song to the next.",
  },
  {
    mode: "contrasts" as const,
    title: "One change at a time",
    about: "One transition, with a single thing altered.",
  },
];

interface ReviewHomeProps {
  client: ReviewClient;
  rows: Comparison[] | null;
  canRender: boolean;
  locked: boolean; // nobody has said who is listening
  onOpen: (comparisonId: string) => void;
  onMade: () => void;
}

/** The library: everything that can be compared three ways, and a way to make more. */
export function ReviewHome({
  client,
  rows,
  canRender,
  locked,
  onOpen,
  onMade,
}: ReviewHomeProps) {
  const item = (row: Comparison) => (
    <li key={row.comparison_id}>
      <button
        type="button"
        disabled={locked || !row.available}
        onClick={() => onOpen(row.comparison_id)}
      >
        <span className={styles.covers}>
          <Cover src={client.coverUrl(row.tracks.a)} />
          <Cover src={client.coverUrl(row.tracks.b)} />
        </span>
        <span className={styles.songs}>
          <b>{row.pair.a}</b>
          <span>into {row.pair.b}</span>
        </span>
        <span>{Math.round(row.duration_ms / 1000)} s</span>
        <span data-status={row.status}>
          {row.available
            ? STATUS[row.status]
            : "Too few versions could be made"}
          {row.available && row.versions < 3
            ? `, ${row.versions} of 3 versions`
            : ""}
        </span>
      </button>
    </li>
  );
  return (
    <main className={styles.home}>
      <header className={styles.homeHead}>
        <h1>Library</h1>
        <p>
          Each comparison plays three versions of one transition without saying
          which is which. Mark what you hear; you can see the answer once you
          finish. Everything stays on this computer.
        </p>
      </header>

      {rows === null ? (
        <p>Loading comparisons.</p>
      ) : (
        GROUPS.map(({ mode, title, about }) => {
          const group = rows.filter((row) => row.mode === mode);
          if (!group.length) return null;
          const open = group.filter((row) => !FINISHED.includes(row.status));
          const done = group.filter((row) => FINISHED.includes(row.status));
          return (
            <section key={mode} className={styles.group}>
              <h2>{title}</h2>
              <p>{about}</p>
              {open.length > 0 && <ul>{open.map(item)}</ul>}
              {done.length > 0 && (
                <details>
                  <summary>Show {done.length} finished</summary>
                  <ul>{done.map(item)}</ul>
                </details>
              )}
            </section>
          );
        })
      )}
      {rows?.length === 0 && (
        <p>
          Nothing to compare yet. Choose two songs below, or build a set with{" "}
          <code>rdj review build</code>.
        </p>
      )}
      {canRender && (
        <NewPair
          client={client}
          onMade={onMade}
          onOpen={locked ? null : onOpen}
        />
      )}
    </main>
  );
}
