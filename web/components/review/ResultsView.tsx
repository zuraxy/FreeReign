"use client";

import { useEffect, useState } from "react";
import type {
  ExportResult,
  Results,
  ReviewClient,
  Tally,
} from "@/lib/review/types";
import styles from "@/components/review/review.module.css";

const WHY_LEFT_OUT: Record<string, string> = {
  draft: "not finished",
  skipped: "skipped",
  partial: "not all three heard",
  synthetic: "test listener",
  repeat: "repeat listen",
};

function Table({ rows, name }: { rows: Record<string, Tally>; name: string }) {
  return (
    <div className={styles.tableWrap}>
      <table>
        <caption>{name}</caption>
        <thead>
          <tr>
            <th scope="col">Version</th>
            <th scope="col">Heard</th>
            <th scope="col">Good</th>
            <th scope="col">Bad</th>
            <th scope="col">Good and bad</th>
            <th scope="col">No verdict</th>
            <th scope="col">Best</th>
            <th scope="col">Best but bad</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(rows).map(([label, t]) => (
            <tr key={label}>
              <th scope="row">{label}</th>
              <td>{t.shown}</td>
              <td>{t.good}</td>
              <td>{t.bad}</td>
              <td>{t.mixed}</td>
              <td>{t.no_verdict}</td>
              <td>{t.best}</td>
              <td>{t.rejected_favorite}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export function ResultsView({
  client,
  onBack,
}: {
  client: ReviewClient;
  onBack: () => void;
}) {
  const [results, setResults] = useState<Results | null>(null);
  const [notes, setNotes] = useState(false);
  const [made, setMade] = useState<ExportResult | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  useEffect(() => {
    client
      .results()
      .then(setResults)
      .catch(() =>
        setProblem("The results couldn’t be loaded. Is the engine running?"),
      );
  }, [client]);
  const left = Object.entries(results?.excluded ?? {});
  return (
    <main className={styles.home}>
      <button type="button" className={styles.quiet} onClick={onBack}>
        All comparisons
      </button>
      <h1>Results</h1>
      {problem && (
        <p className={styles.notice} role="alert">
          {problem}
        </p>
      )}
      {results && (
        <>
          <p className={styles.lead}>
            {results.eligible} of {results.reviews} reviews count, from{" "}
            {Object.keys(results.reviewers).length} listener(s) and{" "}
            {results.pairs} song pair(s).
            {left.length > 0 &&
              ` Left out: ${left.map(([why, n]) => `${WHY_LEFT_OUT[why] ?? why} (${n})`).join(", ")}.`}{" "}
            Only first answers given before seeing the versions are counted.
          </p>
          <p>
            This page names the planners, not which version was which in a
            review you haven’t finished. With few reviews, differences are
            easily chance. These are not Arena votes.
          </p>
          {results.eligible === 0 && (
            <p>Finish a review with all three versions heard to see counts.</p>
          )}
          {Object.keys(results.versions).length > 0 && (
            <Table name="Planner versions" rows={results.versions} />
          )}
          {Object.entries(results.contrasts).map(([name, rows]) => (
            <Table key={name} name={name} rows={rows} />
          ))}
          <section className={styles.export}>
            <h2>Export</h2>
            <p>
              Writes a private folder with every review, a spreadsheet and a
              report. No audio, song titles or names.
            </p>
            <label>
              <input
                type="checkbox"
                checked={notes}
                onChange={(event) => setNotes(event.target.checked)}
              />{" "}
              Include my written notes
            </label>
            <button
              type="button"
              className={styles.primary}
              onClick={() => {
                client
                  .exportReviews(notes)
                  .then((done) => {
                    setMade(done);
                    setProblem(null);
                  })
                  .catch(() => setProblem("The export couldn’t be written."));
              }}
            >
              Export reviews
            </button>
            {made && (
              <p role="status">
                Exported {made.reviews} review(s) to <code>{made.folder}</code>.{" "}
                <a href={client.exportUrl(made.name)}>Download as a zip</a>
              </p>
            )}
          </section>
        </>
      )}
    </main>
  );
}
