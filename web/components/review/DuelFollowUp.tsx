"use client";

import { useState } from "react";
import { Flag } from "lucide-react";
import type { DuelMore, Keep, Side, Sure, Tag } from "@/lib/review/types";
import styles from "@/components/review/arena.module.css";

const PLAY: { value: Keep; label: string }[] = [
  { value: "left", label: "Only A" },
  { value: "right", label: "Only B" },
  { value: "both", label: "Both" },
  { value: "neither", label: "Neither" },
  { value: "unsure", label: "Not sure" },
];
const HOW_SURE: { value: Sure; label: string }[] = [
  { value: "sure", label: "Very sure" },
  { value: "unsure", label: "Just a lean" },
];
const REASONS: { value: Tag; label: string }[] = [
  { value: "a_early", label: "first song left too early" },
  { value: "a_late", label: "first song left too late" },
  { value: "a_fragment", label: "leftover bits of the first song" },
  { value: "b_early", label: "next song too early" },
  { value: "b_late", label: "next song late or cut off" },
  { value: "b_weak", label: "next song starts weak" },
  { value: "two_leads", label: "both songs fight for attention" },
  { value: "lost_momentum", label: "lost momentum" },
  { value: "pulse", label: "beats don’t line up" },
  { value: "bass", label: "bass" },
  { value: "harmony", label: "notes clash" },
  { value: "level", label: "volume jump" },
  { value: "echo", label: "echo" },
  { value: "wrong_song", label: "wrong song" },
  { value: "other", label: "something else" },
];
const SIDES: { side: Side; name: string }[] = [
  { side: "left", name: "A" },
  { side: "right", name: "B" },
];

const clock = (ms: number) =>
  `${Math.floor(ms / 60000)}:${String(Math.floor(ms / 1000) % 60).padStart(2, "0")}`;

interface DuelFollowUpProps {
  busy: boolean;
  /** Where the listener is now, to mark a moment. */
  here: { side: Side; ms: number };
  onSave: (more: DuelMore) => void;
}

/** The questions after a choice and before it is sent. Everything but saving is optional. */
export function DuelFollowUp({ busy, here, onSave }: DuelFollowUpProps) {
  const [keep, setKeep] = useState<Keep | null>(null);
  const [confidence, setConfidence] = useState<Sure | null>(null);
  const [tags, setTags] = useState<Record<Side, Tag[]>>({
    left: [],
    right: [],
  });
  const [mark, setMark] = useState<DuelMore["mark"]>(null);
  const flip = (side: Side, tag: Tag) =>
    setTags((was) => ({
      ...was,
      [side]: was[side].includes(tag)
        ? was[side].filter((t) => t !== tag)
        : [...was[side], tag],
    }));
  const name = (side: Side) => (side === "left" ? "A" : "B");
  return (
    <section className={styles.more} aria-label="About your answer">
      <fieldset>
        <legend>Which would you actually play in a set?</legend>
        <div className={styles.choices}>
          {PLAY.map(({ value, label }) => (
            <label key={value}>
              <input
                type="radio"
                name="keep"
                checked={keep === value}
                onChange={() => setKeep(value)}
              />
              {label}
            </label>
          ))}
        </div>
      </fieldset>
      <details>
        <summary>What bothered you? (optional)</summary>
        <div className={styles.reasons}>
          {SIDES.map(({ side, name: letter }) => (
            <fieldset key={side}>
              <legend>In {letter}</legend>
              {REASONS.map(({ value, label }) => (
                <label key={value}>
                  <input
                    type="checkbox"
                    aria-label={`${letter}: ${label}`}
                    checked={tags[side].includes(value)}
                    onChange={() => flip(side, value)}
                  />
                  {label}
                </label>
              ))}
            </fieldset>
          ))}
        </div>
      </details>
      <div className={styles.choices}>
        {HOW_SURE.map(({ value, label }) => (
          <label key={value}>
            <input
              type="radio"
              name="confidence"
              checked={confidence === value}
              onChange={() => setConfidence(value)}
            />
            {label}
          </label>
        ))}
        <button
          type="button"
          onClick={() => setMark({ side: here.side, ms: Math.round(here.ms) })}
        >
          <Flag size={16} aria-hidden="true" />
          Mark this moment ({name(here.side)} at {clock(here.ms)})
        </button>
        {mark && (
          <span role="status">
            Marked {name(mark.side)} at {clock(mark.ms)}
          </span>
        )}
      </div>
      <button
        type="button"
        className={styles.next}
        disabled={busy}
        onClick={() => onSave({ keep, confidence, tags, mark })}
      >
        Save answer
      </button>
    </section>
  );
}
