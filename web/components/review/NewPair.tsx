"use client";

import { useEffect, useId, useState } from "react";
import type { Job, ReviewClient, Song } from "@/lib/review/types";
import styles from "@/components/review/review.module.css";

const POLL_MS = 2000;
const JOB = "rdj-review-job";
const busy = (job: Job | null) =>
  job?.status === "queued" || job?.status === "running";

function SongPicker({
  client,
  label,
  chosen,
  onChoose,
}: {
  client: ReviewClient;
  label: string;
  chosen: Song | null;
  onChoose: (song: Song | null) => void;
}) {
  const id = useId();
  const [query, setQuery] = useState("");
  const [found, setFound] = useState<Song[]>([]);
  const [problem, setProblem] = useState(false);
  useEffect(() => {
    if (query.trim().length < 2) return;
    let old = false;
    const timer = window.setTimeout(() => {
      client
        .songs(query.trim())
        .then((songs) => {
          if (old) return;
          setFound(songs);
          setProblem(false);
        })
        .catch(() => !old && setProblem(true));
    }, 250);
    return () => {
      old = true;
      window.clearTimeout(timer);
    };
  }, [client, query]);
  const shown = query.trim().length < 2 ? [] : found;
  return (
    <div className={styles.picker}>
      <label htmlFor={id}>{label}</label>
      {chosen ? (
        <p>
          {chosen.artist}, {chosen.title}{" "}
          <button type="button" onClick={() => onChoose(null)}>
            Change
          </button>
        </p>
      ) : (
        <>
          <input
            id={id}
            value={query}
            autoComplete="off"
            placeholder="Artist or title"
            onChange={(event) => setQuery(event.target.value)}
          />
          {problem && <p>Search isn’t answering. Is the engine running?</p>}
          <ul>
            {shown.map((song) => (
              <li key={song.id}>
                <button type="button" onClick={() => onChoose(song)}>
                  <b>{song.title}</b> {song.artist}
                </button>
              </li>
            ))}
          </ul>
        </>
      )}
    </div>
  );
}

export function NewPair({
  client,
  onMade,
  onOpen,
}: {
  client: ReviewClient;
  onMade: () => void;
  onOpen: ((comparisonId: string) => void) | null;
}) {
  const [a, setA] = useState<Song | null>(null);
  const [b, setB] = useState<Song | null>(null);
  const [job, setJob] = useState<Job | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  // Rendering goes on in the engine when this page is closed: pick it up again
  useEffect(() => {
    const id = window.localStorage.getItem(JOB);
    if (!id) return;
    client
      .job(id)
      .then(setJob)
      .catch(() => window.localStorage.removeItem(JOB));
  }, [client]);

  useEffect(() => {
    if (!job || !busy(job)) return;
    const timer = window.setTimeout(() => {
      client
        .job(job.job_id)
        .then((now) => {
          setJob(now);
          setProblem(null);
          if (!busy(now)) onMade();
        })
        .catch(() => {
          setProblem("Lost the engine for a moment; checking again.");
          setJob({ ...job });
        });
    }, POLL_MS);
    return () => window.clearTimeout(timer);
  }, [client, job, onMade]);

  const make = async () => {
    if (!a || !b) return;
    try {
      const made = await client.render(a.id, b.id);
      window.localStorage.setItem(JOB, made.job_id);
      setJob(made);
      setProblem(null);
      if (!busy(made)) onMade();
    } catch (error) {
      setProblem(
        error instanceof Error ? error.message : "That pair can’t be compared.",
      );
    }
  };

  return (
    <section className={styles.newPair}>
      <h2>Compare two other songs</h2>
      <div className={styles.pickers}>
        <SongPicker
          client={client}
          label="Song playing now"
          chosen={a}
          onChoose={setA}
        />
        <SongPicker
          client={client}
          label="Song that comes next"
          chosen={b}
          onChoose={setB}
        />
      </div>
      <button
        type="button"
        className={styles.primary}
        disabled={!a || !b || a.id === b.id || busy(job)}
        onClick={() => void make()}
      >
        Make three versions
      </button>
      <p role="status">
        {a && b && a.id === b.id
          ? "Choose two different songs."
          : job && busy(job)
            ? job.status === "queued"
              ? "Waiting for the engine."
              : `The engine is ${job.step}. You can listen to others meanwhile.`
            : (problem ??
              job?.reason ??
              (job?.comparison_id ? "Your three versions are ready. " : ""))}
        {job?.comparison_id && !busy(job) && onOpen && (
          <button type="button" onClick={() => onOpen(job.comparison_id!)}>
            Listen to it
          </button>
        )}
      </p>
    </section>
  );
}
