"use client";

import { Check, Heart, Pause, Play, X } from "lucide-react";
import {
  REASONS,
  type Arm,
  type Mark,
  type Reason,
  type ReviewAction,
  type Session,
} from "@/lib/review/types";
import { NoteField } from "@/components/review/NoteField";
import { TimeStrip } from "@/components/review/TimeStrip";
import styles from "@/components/review/review.module.css";

const MARKS: { mark: Mark; label: string; icon: typeof X }[] = [
  { mark: "bad", label: "Bad", icon: X },
  { mark: "good", label: "Good", icon: Check },
  { mark: "best", label: "Best of three", icon: Heart },
];

interface VersionCardProps {
  session: Session;
  arm: Arm;
  active: boolean;
  playing: boolean;
  broken: boolean;
  positionMs: number;
  onToggle: () => void;
  act: (action: ReviewAction) => void;
}

export function VersionCard({
  session,
  arm,
  active,
  playing,
  broken,
  positionMs,
  onToggle,
  act,
}: VersionCardProps) {
  const state = session.state.arms[arm.arm]!;
  const name = `Version ${arm.name}`;
  if (!arm.available) {
    return (
      <section className={`${styles.card} ${styles.cardMissing}`}>
        <h2>{name}</h2>
        <p>
          This version couldn’t be made, so this review can’t be used to compare
          all three. You can still judge the other two.
        </p>
        {arm.reveal && <p>{arm.reveal.label}</p>}
      </section>
    );
  }
  const heard = Math.min(100, Math.round(state.coverage * 100));
  const toggleReason = (reason: Reason) =>
    act({
      type: "reasons_changed",
      arm: arm.arm,
      reasons: state.reasons.includes(reason)
        ? state.reasons.filter((r) => r !== reason)
        : [...state.reasons, reason],
    });
  return (
    <section
      className={`${styles.card} ${active ? styles.cardActive : ""}`}
      aria-label={name}
    >
      <header className={styles.cardHead}>
        <button
          type="button"
          className={styles.playVersion}
          aria-label={playing ? `Pause ${name}` : `Play ${name}`}
          onClick={onToggle}
          disabled={broken}
        >
          {playing ? <Pause size={20} /> : <Play size={20} />}
        </button>
        <div>
          <h2>{name}</h2>
          <p className={state.heard ? styles.heardAll : undefined}>
            {broken
              ? "The audio can’t be played. Reload the page to try again."
              : state.heard
                ? "Transition heard"
                : heard
                  ? `${heard}% of the transition heard`
                  : arm.suggested_first && !session.state.first_play
                    ? "Start with this one"
                    : "Not heard yet"}
            {state.plays > 1 ? `, played ${state.plays} times` : ""}
          </p>
        </div>
      </header>
      <TimeStrip
        durationMs={session.duration_ms}
        eventMs={session.event_ms}
        requiredMs={session.required_ms}
        played={state.played}
        marks={session.state.bookmarks.filter((m) => m.arm === arm.arm)}
        positionMs={active ? positionMs : null}
      />
      <div className={styles.marks} role="group" aria-label={`Marks, ${name}`}>
        {MARKS.map(({ mark, label, icon: Icon }) => (
          <button
            key={mark}
            type="button"
            className={styles.mark}
            data-mark={mark}
            aria-pressed={state.marks[mark]}
            aria-label={`${label}, ${name}`}
            onClick={() =>
              act({
                type: "marks_changed",
                arm: arm.arm,
                marks: { [mark]: !state.marks[mark] },
              })
            }
          >
            <Icon
              size={18}
              fill={
                mark === "best" && state.marks.best ? "currentColor" : "none"
              }
            />
            {label}
          </button>
        ))}
      </div>
      <details className={styles.why}>
        <summary>
          Why?{" "}
          {state.reasons.length > 0 && (
            <span>{state.reasons.map((r) => REASONS[r]).join(", ")}</span>
          )}
        </summary>
        <div
          className={styles.reasons}
          role="group"
          aria-label={`Reasons, ${name}`}
        >
          {(Object.keys(REASONS) as Reason[]).map((reason) => (
            <button
              key={reason}
              type="button"
              aria-pressed={state.reasons.includes(reason)}
              onClick={() => toggleReason(reason)}
            >
              {REASONS[reason]}
            </button>
          ))}
        </div>
        <NoteField
          label={`Note on ${name}`}
          saved={state.note}
          onSave={(text) => act({ type: "note_changed", arm: arm.arm, text })}
        />
      </details>
      {arm.reveal && (
        <div className={styles.reveal}>
          <h3>{arm.reveal.label}</h3>
          {arm.reveal.same_as && (
            <p>Sounds identical to {arm.reveal.same_as}.</p>
          )}
          {arm.reveal.why && <p>{arm.reveal.why}</p>}
          <p>
            {Object.keys(arm.reveal.faults ?? {}).length
              ? `Automatic checks flagged: ${Object.keys(arm.reveal.faults!)
                  .map((fault) => fault.replaceAll("_", " "))
                  .join(", ")}.`
              : "Automatic checks flagged nothing."}
          </p>
        </div>
      )}
    </section>
  );
}
