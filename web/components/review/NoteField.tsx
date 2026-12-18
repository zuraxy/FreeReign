"use client";

import { useEffect, useId, useRef, useState } from "react";
import styles from "@/components/review/review.module.css";

const SAVE_AFTER_MS = 700;

interface NoteFieldProps {
  label: string;
  saved: string;
  onSave: (text: string) => void;
}

/** Saves shortly after typing stops, and at once when the field is left. */
export function NoteField({ label, saved, onSave }: NoteFieldProps) {
  const id = useId();
  const [draft, setDraft] = useState<string | null>(null);
  const timer = useRef<number | null>(null);
  const waiting = useRef<string | null>(null);
  const save = useRef(onSave);
  useEffect(() => {
    save.current = onSave;
  });
  const commit = () => {
    if (timer.current) window.clearTimeout(timer.current);
    timer.current = null;
    if (waiting.current !== null) save.current(waiting.current);
    waiting.current = null;
  };
  useEffect(() => {
    const now = () => {
      if (timer.current) window.clearTimeout(timer.current);
      if (waiting.current !== null) save.current(waiting.current);
      waiting.current = null;
    };
    window.addEventListener("pagehide", now);
    return () => {
      window.removeEventListener("pagehide", now);
      now();
    };
  }, []);
  return (
    <div className={styles.note}>
      <label htmlFor={id}>{label}</label>
      <textarea
        id={id}
        rows={2}
        maxLength={2000}
        value={draft ?? saved}
        onChange={(event) => {
          setDraft(event.target.value);
          waiting.current = event.target.value;
          if (timer.current) window.clearTimeout(timer.current);
          timer.current = window.setTimeout(commit, SAVE_AFTER_MS);
        }}
        onBlur={() => {
          commit();
          setDraft(null);
        }}
      />
    </div>
  );
}
