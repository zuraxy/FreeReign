"use client";

import { useEffect, useRef, useState } from "react";
import {
  ArrowLeft,
  ArrowRight,
  Ban,
  Check,
  CircleCheck,
  CircleHelp,
  Headphones,
} from "lucide-react";
import {
  played,
  saveDraft,
  SIDES,
  tried,
  type DuelDraft,
} from "@/lib/review/duels";
import { newId } from "@/lib/review/outbox";
import { ReviewPlayer, type PlayerView } from "@/lib/review/player";
import type {
  Duel,
  DuelClient,
  DuelMore,
  DuelNotes,
  DuelResult,
  DuelVote,
  Outcome,
  Side,
} from "@/lib/review/types";
import { Cover } from "@/components/review/Cover";
import { DuelFollowUp } from "@/components/review/DuelFollowUp";
import {
  ListenCard,
  NAMES,
  ResultCard,
  SongText,
} from "@/components/review/DuelCards";
import { NoteField } from "@/components/review/NoteField";
import { STEP_MS } from "@/components/review/Wave";
import styles from "@/components/review/arena.module.css";

const NOTES: { part: keyof DuelNotes; label: string }[] = [
  { part: "left", label: "Note on A" },
  { part: "right", label: "Note on B" },
  { part: "both", label: "Anything else" },
];

interface DuelStageProps {
  client: DuelClient;
  duel: Duel;
  opened: DuelDraft;
  busy: boolean;
  listener: string;
  result: DuelResult | null;
  volume: number;
  savedNotes: DuelNotes;
  notesOpen: boolean;
  onVolume: (volume: number) => void;
  onNotes: (notes: DuelNotes) => void;
  onNotesOpen: (open: boolean) => void;
  onVote: (vote: DuelVote) => void;
  onSkip: () => void;
  onNext: () => void;
}

function tally(result: DuelResult) {
  if (result.listeners === 1) return "You’re the first to vote on this one.";
  const parts = [
    [result.left.picks, "for A"],
    [result.right.picks, "for B"],
    [result.both_good, "both good"],
    [result.both_bad, "both bad"],
    [result.tie, "about the same"],
  ] as const;
  const said = parts.filter(([n]) => n).map(([n, what]) => `${n} ${what}`);
  return `${result.listeners} votes: ${said.join(", ")}.`;
}

export function DuelStage({
  client,
  duel,
  opened,
  busy,
  listener,
  result,
  volume,
  savedNotes,
  notesOpen,
  onVolume,
  onNotes,
  onNotesOpen,
  onVote,
  onSkip,
  onNext,
}: DuelStageProps) {
  const [draft, setDraft] = useState(opened);
  const [player, setPlayer] = useState<PlayerView>({
    active: duel.suggested_first,
    playing: false,
    position_ms: 0,
    loop: false,
    broken: [],
  });
  // Each card keeps its own place; the number keys switch versions at the same moment
  const [at, setAt] = useState<Record<Side, number>>({ left: 0, right: 0 });
  const [notes, setNotes] = useState(savedNotes);
  // Study pairs ask more before the answer is sent; until then the choice can change
  const [picked, setPicked] = useState<Outcome | null>(null);
  const written = useRef(savedNotes);
  const audio = useRef<ReviewPlayer | null>(null);
  const latest = useRef(opened);
  const next = useRef<HTMLButtonElement>(null);

  useEffect(() => {
    const sound = new ReviewPlayer({
      clips: SIDES.map((side) => ({
        arm: side,
        url: client.duelMediaUrl(duel, side),
      })),
      durationMs: duel.duration_ms,
      eventMs: duel.event_ms,
      whole: client.wholeClips,
      start: { active: duel.suggested_first, position_ms: 0 },
      onChange: (view) => {
        setPlayer(view);
        setAt((was) => ({ ...was, [view.active as Side]: view.position_ms }));
      },
      onStretch: ({ arm, start_ms, end_ms }) => {
        if (latest.current.vote) return; // answered: what was heard is settled
        latest.current = played(latest.current, arm as Side, [
          start_ms,
          end_ms,
        ]);
        saveDraft(listener, latest.current);
        setDraft(latest.current);
      },
      onRest: () => {},
    });
    audio.current = sound;
    const leaving = () => sound.flush();
    window.addEventListener("pagehide", leaving);
    return () => {
      window.removeEventListener("pagehide", leaving);
      sound.dispose();
    };
  }, [client, duel, listener]);

  useEffect(() => audio.current?.setVolume(volume), [duel, volume]);
  useEffect(() => {
    if (result) next.current?.focus();
  }, [result]);

  const on = (side: Side) => player.active === side && player.playing;
  const toggle = (side: Side) =>
    on(side)
      ? audio.current?.pause()
      : void audio.current?.play(side, at[side]);
  const seek = (side: Side, ms: number) => {
    const to = Math.min(Math.max(0, ms), duel.duration_ms);
    if (player.active === side) audio.current?.seek(to);
    else setAt((was) => ({ ...was, [side]: to }));
  };
  const answer = (outcome: Outcome, more: Partial<DuelMore> = {}) => {
    audio.current?.pause();
    const { played: spans, first_play } = latest.current;
    const vote: DuelVote = {
      vote_id: newId(),
      reviewer: listener,
      duel_id: duel.duel_id,
      outcome,
      played: spans,
      first_play,
      ...more,
    };
    latest.current = { ...latest.current, vote };
    saveDraft(listener, latest.current);
    setDraft(latest.current);
    onVote(vote);
  };

  const writeNote = (part: keyof DuelNotes, text: string) => {
    if (written.current[part] === text) return;
    written.current = { ...written.current, [part]: text };
    setNotes(written.current);
    onNotes(written.current);
  };

  useEffect(() => {
    const onKey = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      if (event.ctrlKey || event.metaKey || event.altKey) return;
      // The waveform takes its own keys, and arrows move the volume when it has the focus
      if (target.closest("textarea, input:not([type=range])")) return;
      if (target.closest("input") && event.key.startsWith("Arrow")) return;
      const side = player.active as Side;
      if (event.key === " ") {
        if (target.closest("button, a, summary")) return;
        toggle(side);
      } else if (event.key === "1" || event.key === "2")
        void audio.current?.play(SIDES[Number(event.key) - 1]!);
      else if (event.key === "ArrowLeft") seek(side, at[side] - STEP_MS);
      else if (event.key === "ArrowRight") seek(side, at[side] + STEP_MS);
      else if (event.key.toLowerCase() === "l")
        audio.current?.setLoop(!player.loop);
      else return;
      event.preventDefault();
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  });

  // What plays now is added to the draft when it stops
  const inChange = (side: Side) =>
    on(side) &&
    at[side] > duel.required_ms[0] &&
    at[side] < duel.required_ms[1];
  const untouched = SIDES.some(
    (side) => !tried(draft, duel, side) && !inChange(side),
  );
  const chosen = result?.outcome ?? draft.vote?.outcome ?? picked;
  const first = NAMES[duel.suggested_first];
  const hint = untouched
    ? `Start with ${first}. Play some of both transitions so your vote counts.`
    : duel.ask
      ? "Choose when you’re ready. You can change it until you save."
      : "Vote when you’re ready. Your vote is final.";

  const song = duel.songs.a;
  const facts = song
    ? [`${Math.round(song.bpm)} BPM`, song.camelot, song.genre].filter(Boolean)
    : [];
  const active = (side: Side) =>
    result ? result.outcome === side : player.active === side;
  const card = (side: Side) => ({
    client,
    duel,
    side,
    active: active(side),
    playing: on(side),
    broken: player.broken.includes(side),
    onToggle: () => void toggle(side),
  });
  const vote = (outcome: Outcome, label: string, icon: React.ReactNode) => (
    <button
      type="button"
      data-outcome={outcome}
      disabled={busy || draft.vote !== null}
      aria-pressed={chosen === outcome}
      onClick={() => (duel.ask ? setPicked(outcome) : answer(outcome))}
    >
      {icon}
      <span>{label}</span>
      {chosen === outcome && (
        <i className={styles.chosen} aria-hidden="true">
          <Check size={18} />
        </i>
      )}
    </button>
  );
  return (
    <>
      <section className={styles.start} aria-label="Starting track">
        <span className={styles.startTag}>Starting track</span>
        <Cover src={client.coverUrl(duel.tracks.a)} />
        <div>
          <SongText duel={duel} which="a" />
          {facts.length > 0 && (
            <p>
              {facts.map((fact) => (
                <span key={fact}>{fact}</span>
              ))}
            </p>
          )}
        </div>
      </section>
      <div className={styles.fork} aria-hidden="true">
        {SIDES.map((side) => (
          <span
            key={side}
            data-side={side}
            data-active={active(side) || undefined}
          />
        ))}
        <i />
      </div>
      <div className={styles.cards}>
        {SIDES.map((side) =>
          result ? (
            <ResultCard key={side} {...card(side)} result={result} />
          ) : (
            <ListenCard
              key={side}
              {...card(side)}
              positionMs={at[side]}
              loop={player.loop}
              volume={volume}
              onSeek={(ms) => seek(side, ms)}
              onVolume={onVolume}
            />
          ),
        )}
      </div>
      {duel.ask && !result && <p className={styles.task}>{duel.ask.task}</p>}
      <p className={styles.hint} id="hint" role="status">
        {!result && <Headphones size={26} aria-hidden="true" />}
        {result ? tally(result) : hint}
      </p>
      <div
        className={styles.votes}
        data-done={result ? true : undefined}
        role="group"
        aria-labelledby="hint"
      >
        {vote("left", "A is better", <ArrowLeft size={24} />)}
        {vote("both_bad", "Both are bad", <Ban size={24} />)}
        {vote("both_good", "Both are good", <CircleCheck size={24} />)}
        {vote("right", "B is better", <ArrowRight size={24} />)}
      </div>
      {duel.ask && (!result || result.outcome === "tie") && (
        <div className={styles.aside}>
          {vote("tie", "Can’t tell", <CircleHelp size={20} />)}
          {!result && (
            <button
              type="button"
              disabled={busy || draft.vote !== null}
              onClick={onSkip}
            >
              Skip for now
            </button>
          )}
        </div>
      )}
      {duel.ask && picked && !result && !draft.vote && (
        <DuelFollowUp
          busy={busy}
          here={{
            side: player.active as Side,
            ms: at[player.active as Side],
          }}
          onSave={(more) => answer(picked, more)}
        />
      )}
      <details
        className={styles.notes}
        open={notesOpen}
        onToggle={(event) => onNotesOpen(event.currentTarget.open)}
      >
        <summary>
          <span>Notes</span>
          {!notesOpen && Object.values(notes).some(Boolean) && (
            <i>You wrote something here</i>
          )}
        </summary>
        <div>
          {NOTES.map(({ part, label }) => (
            <NoteField
              key={part}
              label={label}
              saved={notes[part]}
              onSave={(text) => writeNote(part, text)}
            />
          ))}
        </div>
      </details>
      {duel.ask && result && (
        <p className={styles.keys}>
          Clicked the wrong one? Write it in the notes. Your first answer stays
          as it was, and the note counts as a correction.
        </p>
      )}
      {result ? (
        <button
          ref={next}
          type="button"
          className={styles.next}
          onClick={onNext}
        >
          Next round
        </button>
      ) : (
        <p className={styles.keys}>
          Keys: 1 and 2 switch between A and B at the same moment. Space pauses,
          arrows move 5 seconds, L loops the transition.
        </p>
      )}
    </>
  );
}
