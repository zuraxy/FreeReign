"use client";

import { useState } from "react";
import styles from "@/components/review/review.module.css";

const NAME = /^[a-z0-9][a-z0-9_-]{0,23}$/;

export function ListenerForm({ onDone }: { onDone: (name: string) => void }) {
  const [name, setName] = useState("");
  const wanted = name.trim().toLowerCase();
  return (
    <form
      className={styles.who}
      onSubmit={(event) => {
        event.preventDefault();
        if (NAME.test(wanted)) onDone(wanted);
      }}
    >
      <label htmlFor="listener">Who is listening?</label>
      <input
        id="listener"
        value={name}
        autoComplete="off"
        maxLength={24}
        placeholder="a nickname"
        onChange={(event) => setName(event.target.value)}
      />
      <button
        type="submit"
        className={styles.primary}
        disabled={!NAME.test(wanted)}
      >
        Start listening
      </button>
      <p>
        Letters, numbers, - and _. Each listener gets their own order and marks.
        Names that start with test- are never counted.
      </p>
    </form>
  );
}
