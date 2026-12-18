"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { Copy, Headphones } from "lucide-react";
import {
  PackReviewClient,
  type Pack,
  type PackResult,
} from "@/lib/review/PackReviewClient";
import { connectShared } from "@/lib/review/shared";
import { DuelRoom } from "@/components/review/DuelRoom";
import arena from "@/components/review/arena.module.css";
import styles from "@/components/review/pack.module.css";

const LOOKING = "test-looking";

interface PackAppProps {
  load: () => Promise<Pack>;
  readResult: (duelId: string) => Promise<PackResult>;
}

const browserStorage = () => {
  try {
    return window.localStorage;
  } catch {
    return null; // blocked in this frame
  }
};

/** The Arena as a page of its own, for the one person a listening pack was made for. */
export function PackApp({ load, readResult }: PackAppProps) {
  const [pack, setPack] = useState<Pack | null>(null);
  const [failed, setFailed] = useState(false);
  const [client, setClient] = useState<PackReviewClient | null>(null);
  const [looking, setLooking] = useState(false);
  const [room, setRoom] = useState(0); // a new one when answers arrive from another device
  const [state, setState] = useState({
    votes: 0,
    notes: 0,
    unsent: 0,
    connected: false,
  });
  const [copied, setCopied] = useState<"no" | "yes" | "by-hand">("no");

  useEffect(() => {
    load().then(setPack, () => setFailed(true));
  }, [load]);

  const open = useMemo(() => {
    if (!pack) return 0;
    const own = new PackReviewClient(pack, readResult, browserStorage());
    return pack.duels.length - own.answers().votes.length;
  }, [pack, readResult]);

  const start = (from: Pack, onlyLooking: boolean) => {
    const storage = onlyLooking ? null : browserStorage();
    const made = new PackReviewClient(from, readResult, storage);
    made.changed = () => {
      setCopied("no");
      setState({
        votes: made.answers().votes.length,
        notes: made.answers().notes.length,
        unsent: made.unsent,
        connected: made.connected,
      });
    };
    made.changed();
    setLooking(onlyLooking);
    setClient(made);
    if (onlyLooking) return;
    connectShared(from)
      .then(async (shared) => {
        if (shared && (await made.connect(shared))) setRoom((n) => n + 1);
      })
      .catch(() => undefined); // not reachable: the copy button is the way back
  };

  const answers = client ? JSON.stringify(client.answers()) : "";
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(answers);
      setCopied("yes");
    } catch {
      setCopied("by-hand");
    }
  };
  const nothing = useCallback(() => undefined, []);
  const saved = state.connected && state.unsent === 0;
  const status = () => {
    if (copied === "yes")
      return "Copied. Paste it in a message to the person who sent you this page.";
    if (saved)
      return "Your answers are saved here as you go. There is nothing to send.";
    return "Your answers are kept in this browser. When you’re done, copy them and send them back.";
  };

  const copyButton = state.votes + state.notes > 0 && (
    <button type="button" className={styles.copy} onClick={() => void copy()}>
      <Copy size={18} aria-hidden="true" />
      Copy my answers ({state.votes})
    </button>
  );
  return (
    <div className={arena.shell}>
      <header className={`${arena.header} ${styles.header}`}>
        <div className={arena.brand}>
          <span className={arena.mark} aria-hidden="true" />
          Route DJ
        </div>
        {client && (
          <div className={styles.status}>
            <p role="status">
              {looking ? "You’re only looking: answers aren’t kept." : status()}
            </p>
            {!looking && copyButton}
          </div>
        )}
      </header>
      {copied === "by-hand" && (
        <div className={styles.byHand}>
          <label htmlFor="answers">Your answers</label>
          <textarea
            id="answers"
            readOnly
            value={answers}
            rows={4}
            onFocus={(event) => event.target.select()}
          />
          <p>
            Copying didn’t work here. Select this text, copy it, and send it
            back.
          </p>
        </div>
      )}
      {failed && (
        <p className={arena.notice} role="alert">
          The listening set didn’t load. Reload the page to try again.
        </p>
      )}
      {pack && !client && (
        <main className={styles.welcome}>
          <h1>Transition Arena</h1>
          <p>
            You’ll hear two versions of the same transition between two songs, A
            and B. Say which is better. How they differ shows only after you
            answer. Every round has room for notes.
          </p>
          <p className={styles.note}>
            <Headphones size={22} aria-hidden="true" />
            {open} {open === 1 ? "pair" : "pairs"} to go, about a minute each.
            Use headphones or good speakers. You can stop and come back.
          </p>
          <div>
            <button
              type="button"
              className={styles.primary}
              onClick={() => start(pack, false)}
            >
              I’m {pack.listener}, start
            </button>
            <button type="button" onClick={() => start(pack, true)}>
              Just looking
            </button>
          </div>
          <p>
            This set was made for {pack.listener}. Please don’t pass the link
            on: the music belongs to its artists.
          </p>
        </main>
      )}
      {client && (
        <DuelRoom
          key={room}
          client={client}
          listener={looking ? LOOKING : pack!.listener}
          onQueue={nothing}
          away="The next round didn’t load. Reload the page to try again."
          empty={
            looking || saved ? (
              <p>Thank you. That was the whole set.</p>
            ) : (
              <p>
                Thank you. One last step: copy your answers with the button at
                the top, and send them back.
              </p>
            )
          }
        />
      )}
    </div>
  );
}
