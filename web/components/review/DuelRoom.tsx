"use client";

import {
  useCallback,
  useEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { AudioLines } from "lucide-react";
import {
  blankDraft,
  blankNotes,
  loadDraft,
  loadWaitingNotes,
  saveDraft,
  saveWaitingNotes,
  type WaitingNotes,
} from "@/lib/review/duels";
import {
  RefusedError,
  type DuelClient,
  type DuelNotes,
  type DuelQueue,
  type DuelVote,
} from "@/lib/review/types";
import { DuelStage } from "@/components/review/DuelStage";
import styles from "@/components/review/arena.module.css";

const RETRY_MS = 4000;

interface DuelRoomProps {
  client: DuelClient;
  listener: string;
  onQueue: (queue: DuelQueue) => void;
  /** What to say when duels can't be read, and what to do when all are answered. */
  away?: string;
  empty?: ReactNode;
}

const MORE = (
  <p>
    Make the next batch with{" "}
    <code>rdj learn sample --cohort discovery --seed 2</code>, then come back
    here.
  </p>
);

/** One duel after another. An answer stays in the browser until the engine has it. */
export function DuelRoom({
  client,
  listener,
  onQueue,
  away = "The engine isn’t answering. Start it with `rdj serve`, then try again.",
  empty = MORE,
}: DuelRoomProps) {
  const [queue, setQueue] = useState<DuelQueue | null>(null);
  // The engine's reply to an answer: its result stays up until the listener moves on
  const [reply, setReply] = useState<DuelQueue | null>(null);
  const [unsent, setUnsent] = useState<DuelVote | null>(null);
  const [problem, setProblem] = useState<string | null>(null);
  const [volume, setVolume] = useState(1);
  const [before, setBefore] = useState<number | null>(null); // answered when the page opened
  const [notesOpen, setNotesOpen] = useState(false);
  const [noteProblem, setNoteProblem] = useState<string | null>(null);
  const waiting = useRef<WaitingNotes | null>(null);
  const sending = useRef<Promise<void>>(Promise.resolve());

  const send = useCallback(
    async (vote: DuelVote | null) => {
      try {
        const got = vote
          ? await client.vote(vote)
          : await client.nextDuel(listener);
        if (vote) saveDraft(listener, null);
        onQueue(got);
        setBefore((was) => was ?? got.answered - (vote ? 1 : 0));
        setUnsent(null);
        setProblem(null);
        setReply(got);
        setQueue((shown) =>
          got.result && shown?.duel?.duel_id === got.result.duel_id
            ? shown
            : got,
        );
      } catch (error) {
        if (error instanceof RefusedError && vote) {
          // Answered already in another window, or no longer there: move on
          saveDraft(listener, null);
          setUnsent(null);
          setQueue(await client.nextDuel(listener).catch(() => null));
          setProblem(`That answer wasn’t used: ${error.message}.`);
          return;
        }
        setUnsent(vote);
        setProblem(
          vote
            ? "Not saved yet. The engine isn’t answering; trying again."
            : away,
        );
      }
    },
    [away, client, listener, onQueue],
  );

  /** Notes go one after another, so that an older text never lands on a newer one. */
  const sendNotes = useCallback(() => {
    const settle = (id: string, notes: DuelNotes) => {
      const left = { ...waiting.current };
      if (left[id] === notes) delete left[id];
      waiting.current = left;
      saveWaitingNotes(listener, left);
    };
    sending.current = sending.current.then(async () => {
      waiting.current ??= loadWaitingNotes(listener);
      let said: string | null = null;
      for (const [id, notes] of Object.entries(waiting.current)) {
        try {
          await client.note(listener, id, notes);
          settle(id, notes);
        } catch (error) {
          if (error instanceof RefusedError) {
            settle(id, notes);
            said = `That note wasn’t saved: ${error.message}.`;
          } else {
            said = "Your note isn’t saved yet; trying again.";
            break;
          }
        }
      }
      setNoteProblem(said);
    });
  }, [client, listener]);

  const writeNotes = (duelId: string, notes: DuelNotes) => {
    waiting.current = {
      ...(waiting.current ?? loadWaitingNotes(listener)),
      [duelId]: notes,
    };
    saveWaitingNotes(listener, waiting.current);
    sendNotes();
  };

  useEffect(() => {
    sendNotes();
    const again = setInterval(() => {
      if (Object.keys(waiting.current ?? {}).length) sendNotes();
    }, RETRY_MS);
    return () => clearInterval(again);
  }, [sendNotes]);

  useEffect(() => {
    const first = setTimeout(
      () => void send(loadDraft(listener)?.vote ?? null),
      0,
    );
    return () => clearTimeout(first);
  }, [listener, send]);

  useEffect(() => {
    if (!unsent) return;
    const again = setInterval(() => void send(unsent), RETRY_MS);
    return () => clearInterval(again);
  }, [send, unsent]);

  /** Another pair instead of this one: the next (`skip`) or a chosen one (`pick`). */
  const turnTo = async (how: "skip" | "pick", duelId: string) => {
    try {
      const got = await client[how](listener, duelId);
      saveDraft(listener, null);
      onQueue(got);
      setReply(got);
      setQueue(got);
      setProblem(null);
      window.scrollTo(0, 0);
    } catch {
      setProblem(away);
    }
  };

  const duel = queue?.duel;
  // Only what was open when the page opened counts, all of it in one run
  const done = queue ? queue.answered - (before ?? 0) : 0;
  const open = queue ? queue.total - (before ?? 0) : 0;
  const left = queue?.left ?? [];
  return (
    <main className={styles.arena}>
      <div className={styles.title}>
        <AudioLines size={38} aria-hidden="true" />
        <h1>Transition Arena</h1>
        <AudioLines size={38} aria-hidden="true" />
      </div>
      {duel && (
        <div className={styles.rounds}>
          <p>
            Pair {done + 1} of {open}
          </p>
          <div aria-hidden="true">
            <i style={{ width: `${(100 * (done + 1)) / open}%` }} />
          </div>
          {left.length > 1 && reply?.result?.duel_id !== duel.duel_id && (
            <details key={duel.duel_id}>
              <summary>Show all {left.length} open pairs</summary>
              <ol aria-label="Open pairs">
                {left.map(({ duel_id, pair }) => (
                  <li key={duel_id}>
                    <button
                      type="button"
                      aria-current={duel_id === duel.duel_id || undefined}
                      onClick={() => void turnTo("pick", duel_id)}
                    >
                      {pair.a} → {pair.b}
                    </button>
                  </li>
                ))}
              </ol>
            </details>
          )}
        </div>
      )}
      {problem && (
        <p className={styles.notice} role="alert">
          {problem}{" "}
          <button type="button" onClick={() => void send(unsent)}>
            Try now
          </button>
        </p>
      )}
      {noteProblem && (
        <p className={styles.notice} role="status">
          {noteProblem}
        </p>
      )}
      {duel && (
        <DuelStage
          key={duel.duel_id}
          client={client}
          duel={duel}
          opened={
            loadDraft(listener)?.duel_id === duel.duel_id
              ? loadDraft(listener)!
              : blankDraft(duel.duel_id)
          }
          busy={unsent !== null}
          listener={listener}
          result={reply?.result?.duel_id === duel.duel_id ? reply.result : null}
          volume={volume}
          savedNotes={
            loadWaitingNotes(listener)[duel.duel_id] ??
            queue.notes ??
            blankNotes()
          }
          notesOpen={notesOpen}
          onVolume={setVolume}
          onNotes={(notes) => writeNotes(duel.duel_id, notes)}
          onNotesOpen={setNotesOpen}
          onVote={(vote) => void send(vote)}
          onSkip={() => void turnTo("skip", duel.duel_id)}
          onNext={() => {
            setQueue(reply);
            window.scrollTo(0, 0);
          }}
        />
      )}
      {queue && !duel && (
        <div className={styles.empty}>
          <h2>
            {queue.total ? "Everything is answered" : "No pairs are waiting"}
          </h2>
          {empty}
        </div>
      )}
      {!queue && !problem && <p>Loading the next pair.</p>}
    </main>
  );
}
