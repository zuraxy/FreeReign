"use client";

import { useEffect } from "react";
import {
  Bookmark as BookmarkIcon,
  Pause,
  Play,
  Repeat,
  RotateCcw,
  Trash2,
} from "lucide-react";
import { newId } from "@/lib/review/outbox";
import { fromEvent } from "@/lib/review/state";
import type { Mark, PairFit, ReviewClient, Session } from "@/lib/review/types";
import { NoteField } from "@/components/review/NoteField";
import { useReviewRoom } from "@/components/review/useReviewRoom";
import { VersionCard } from "@/components/review/VersionCard";
import styles from "@/components/review/review.module.css";

const STEP_MS = 5000;
const LEAD_IN_MS = 8000;
const FITS: { fit: PairFit; label: string }[] = [
  { fit: "yes", label: "Yes" },
  { fit: "unsure", label: "Not sure" },
  { fit: "no", label: "No" },
];
const MARK_KEYS: Record<string, Mark> = { x: "bad", g: "good", b: "best" };

interface ReviewRoomProps {
  client: ReviewClient;
  opened: Session;
  onLeave: () => void;
  onNext: () => void;
  onAgain: () => void;
}

export function ReviewRoom({
  client,
  opened,
  onLeave,
  onNext,
  onAgain,
}: ReviewRoomProps) {
  const { view, player, act, controls } = useReviewRoom(client, opened);
  const { session, save, notice } = view;
  const { state } = session;
  const name = (arm: string) =>
    session.arms.find((a) => a.arm === arm)?.name ?? "";
  const playable = session.arms.filter((arm) => arm.available);
  const unheard = playable.filter((arm) => !state.arms[arm.arm]?.heard);
  const marked = Object.values(state.arms).some((arm) =>
    Object.values(arm.marks).some(Boolean),
  );
  const addMoment = () => {
    if (!player.active) return;
    act({
      type: "bookmark_added",
      arm: player.active,
      id: newId(),
      at_ms: Math.round(Math.min(player.position_ms, session.duration_ms)),
      reason: null,
    });
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      if (target.closest("input, textarea, select")) return;
      const arm = session.arms[Number(event.key) - 1];
      const mark = MARK_KEYS[event.key.toLowerCase()];
      if (event.key === " ") {
        if (target.closest("button, summary, a")) return;
        controls.toggle();
      } else if (arm?.available) controls.play(arm.arm);
      else if (event.key === "ArrowLeft")
        controls.seek(player.position_ms - STEP_MS);
      else if (event.key === "ArrowRight")
        controls.seek(player.position_ms + STEP_MS);
      else if (event.key.toLowerCase() === "m") addMoment();
      else if (mark && player.active && state.arms[player.active])
        act({
          type: "marks_changed",
          arm: player.active,
          marks: { [mark]: !state.arms[player.active]!.marks[mark] },
        });
      else return;
      event.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  return (
    <main className={styles.room}>
      <div className={styles.roomTop}>
        <button type="button" className={styles.quiet} onClick={onLeave}>
          All comparisons
        </button>
        <p className={styles.save} data-state={save} role="status">
          {save === "saved"
            ? "Saved"
            : save === "saving"
              ? "Saving"
              : "Not saved yet. The engine isn’t answering; trying again."}
          {save === "retrying" && (
            <button type="button" onClick={controls.retry}>
              Try now
            </button>
          )}
        </p>
      </div>
      <h1 className={styles.pair}>
        <span>{session.pair.a}</span> into <span>{session.pair.b}</span>
      </h1>
      <p className={styles.lead}>
        {session.mode === "versions"
          ? "The same two songs, mixed three ways."
          : "The same transition with one thing changed each time."}{" "}
        Marks are independent: use any, all or none on each version.
      </p>
      {notice && (
        <p className={styles.notice} role="alert">
          {notice}
        </p>
      )}

      <div className={styles.transport}>
        <button
          type="button"
          className={styles.playMain}
          aria-label={player.playing ? "Pause" : "Play"}
          onClick={() => controls.toggle()}
        >
          {player.playing ? <Pause size={22} /> : <Play size={22} />}
        </button>
        <div className={styles.scrub}>
          <input
            type="range"
            min={0}
            max={session.duration_ms}
            step={100}
            value={Math.min(player.position_ms, session.duration_ms)}
            aria-label="Time in the transition"
            aria-valuetext={`${fromEvent(player.position_ms, session.event_ms)} from the handover`}
            onChange={(event) => controls.seek(Number(event.target.value))}
          />
          <div
            className={styles.handover}
            style={{
              left: `${(100 * session.event_ms) / session.duration_ms}%`,
            }}
          >
            New song takes over
          </div>
        </div>
        <output className={styles.time}>
          {player.active ? `${name(player.active)} ` : ""}
          {fromEvent(player.position_ms, session.event_ms)}
        </output>
        <div className={styles.tools}>
          <button
            type="button"
            onClick={() => controls.seek(session.event_ms - LEAD_IN_MS)}
          >
            Go to handover
          </button>
          <button type="button" onClick={() => controls.seek(0)}>
            <RotateCcw size={15} /> Start over
          </button>
          <button
            type="button"
            aria-pressed={player.loop}
            onClick={() => controls.setLoop(!player.loop)}
          >
            <Repeat size={15} /> Loop handover
          </button>
          <button type="button" onClick={addMoment} disabled={!player.active}>
            <BookmarkIcon size={15} /> Mark this moment
          </button>
        </div>
      </div>

      <div className={styles.cards}>
        {session.arms.map((arm) => (
          <VersionCard
            key={arm.arm}
            session={session}
            arm={arm}
            active={player.active === arm.arm}
            playing={player.playing && player.active === arm.arm}
            broken={player.broken.includes(arm.arm)}
            positionMs={player.position_ms}
            onToggle={() => controls.toggle(arm.arm)}
            act={act}
          />
        ))}
      </div>

      <div className={styles.rest}>
        {state.bookmarks.length > 0 && (
          <section>
            <h2>Marked moments</h2>
            <ul className={styles.moments}>
              {state.bookmarks.map((mark) => (
                <li key={mark.id}>
                  <button
                    type="button"
                    onClick={() => {
                      controls.seek(Math.max(0, mark.at_ms - 2000));
                      controls.play(mark.arm);
                    }}
                  >
                    <Play size={13} /> {name(mark.arm)},{" "}
                    {fromEvent(mark.at_ms, session.event_ms)}
                  </button>
                  <button
                    type="button"
                    aria-label={`Remove moment ${name(mark.arm)} ${fromEvent(mark.at_ms, session.event_ms)}`}
                    onClick={() =>
                      act({ type: "bookmark_removed", id: mark.id })
                    }
                  >
                    <Trash2 size={14} />
                  </button>
                </li>
              ))}
            </ul>
          </section>
        )}
        <fieldset className={styles.fit}>
          <legend>
            Do these two songs belong together, however they’re mixed?
          </legend>
          {FITS.map(({ fit, label }) => (
            <button
              key={fit}
              type="button"
              aria-pressed={state.pair_fit === fit}
              onClick={() =>
                act({
                  type: "pair_fit_changed",
                  fit: state.pair_fit === fit ? null : fit,
                })
              }
            >
              {label}
            </button>
          ))}
        </fieldset>
        <NoteField
          label="Anything else about this comparison"
          saved={state.note}
          onSave={(text) => act({ type: "note_changed", text })}
        />
      </div>

      {state.submitted ? (
        <div className={styles.finish}>
          <p>
            {state.edited_unblinded
              ? "Your first answer is kept as you sent it. Changes made after seeing the versions are stored separately."
              : "Your review is saved. Changes from here on don’t replace it."}
          </p>
          <div>
            {!state.revealed && (
              <button type="button" onClick={() => act({ type: "reveal" })}>
                Show which is which
              </button>
            )}
            <button type="button" onClick={onAgain}>
              Review it again
            </button>
            <button type="button" className={styles.primary} onClick={onNext}>
              Next comparison
            </button>
          </div>
        </div>
      ) : (
        <div className={styles.finish}>
          <p>
            {unheard.length
              ? `Not fully heard yet: ${unheard.map((arm) => arm.name).join(", ")}. You can finish now, but a partial review isn’t used to compare versions.`
              : marked
                ? "All versions heard."
                : "All versions heard. You can also finish without any marks."}
          </p>
          <div>
            <button
              type="button"
              onClick={() => {
                controls.pause();
                act({ type: "skip" });
                onNext();
              }}
            >
              Skip this one
            </button>
            <button
              type="button"
              className={styles.primary}
              onClick={() => {
                controls.pause();
                act({ type: "submit" });
              }}
            >
              Finish review
            </button>
          </div>
        </div>
      )}
      <p className={styles.keys}>
        Keys: 1, 2, 3 play a version. Space pauses. Left and right move 5
        seconds. X, G and B mark the one playing bad, good or best. M marks the
        moment.
      </p>
    </main>
  );
}
