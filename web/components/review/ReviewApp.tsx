"use client";

import { useCallback, useEffect, useMemo, useState } from "react";
import { ApiReviewClient } from "@/lib/review/ApiReviewClient";
import { sendLeftovers } from "@/lib/review/outbox";
import type {
  Comparison,
  DuelQueue,
  ReviewClient,
  Session,
} from "@/lib/review/types";
import { ArenaHeader, type Page } from "@/components/review/ArenaHeader";
import { DuelRoom } from "@/components/review/DuelRoom";
import { ListenerForm } from "@/components/review/ListenerForm";
import { ResultsView } from "@/components/review/ResultsView";
import { ReviewHome } from "@/components/review/ReviewHome";
import { ReviewRoom } from "@/components/review/ReviewRoom";
import arena from "@/components/review/arena.module.css";
import styles from "@/components/review/review.module.css";

const LISTENER = "rdj-review-listener";
const LAST = "rdj-review-open";
const said = (error: unknown) =>
  error instanceof TypeError
    ? "The engine isn’t answering. Start it with `rdj serve`, then try again."
    : error instanceof Error
      ? error.message
      : "Something went wrong. Try again.";

/** `/review?set=v4-r01` asks about that set only. */
const namedSet = () =>
  typeof window === "undefined"
    ? null
    : new URLSearchParams(window.location.search).get("set");

/** Controller of the listening room: who is listening, what is open, and the list. */
export function ReviewApp({ client: supplied }: { client?: ReviewClient }) {
  const client = useMemo(
    () => supplied ?? new ApiReviewClient(undefined, undefined, namedSet()),
    [supplied],
  );
  const [listener, setListener] = useState<string | null>(null); // null: not looked up yet
  const [rows, setRows] = useState<Comparison[] | null>(null);
  const [canRender, setCanRender] = useState(false);
  const [session, setSession] = useState<Session | null>(null);
  const [page, setPage] = useState<Page>("arena");
  const [duels, setDuels] = useState<DuelQueue | null>(null);
  const [problem, setProblem] = useState<string | null>(null);

  const load = useCallback(
    async (who: string) => {
      try {
        const got = await client.comparisons(who);
        setRows(got.comparisons);
        setCanRender(got.can_render);
        setProblem(null);
        return got.comparisons;
      } catch (error) {
        setProblem(said(error));
        return null;
      }
    },
    [client],
  );

  const open = useCallback(
    async (comparisonId: string, who: string, again = false) => {
      try {
        const got = await client.open(comparisonId, who, again);
        window.sessionStorage.setItem(LAST, got.comparison_id);
        setSession(got);
        setPage("library");
        setProblem(null);
        window.scrollTo(0, 0);
      } catch (error) {
        setProblem(said(error));
      }
    },
    [client],
  );

  // After a refresh: the same listener, and the review that was open
  useEffect(() => {
    let gone = false;
    void (async () => {
      await sendLeftovers(client, window.localStorage).catch(() => undefined);
      const who = window.localStorage.getItem(LISTENER) ?? "";
      const last = window.sessionStorage.getItem(LAST);
      if (gone) return;
      setListener(who);
      await load(who);
      if (!gone && who && last) await open(last, who);
    })();
    return () => {
      gone = true;
    };
  }, [client, load, open]);

  const leave = useCallback(() => {
    window.sessionStorage.removeItem(LAST);
    setSession(null);
    void load(listener ?? "");
  }, [listener, load]);

  const next = useCallback(async () => {
    const list = (await load(listener ?? "")) ?? [];
    const from = list.findIndex(
      (row) => row.comparison_id === session?.comparison_id,
    );
    const todo = [...list.slice(from + 1), ...list.slice(0, Math.max(from, 0))]
      .filter((row) => row.available)
      .find((row) => row.status === "new" || row.status === "draft");
    if (todo) await open(todo.comparison_id, listener ?? "");
    else leave();
  }, [leave, listener, load, open, session]);

  const choose = (who: string) => {
    window.localStorage.setItem(LISTENER, who);
    setListener(who);
    setDuels(null);
    void load(who);
  };
  const go = (to: Page) => {
    if (session) leave();
    setPage(to);
    window.scrollTo(0, 0);
  };

  let body;
  if (session) {
    body = (
      <ReviewRoom
        key={session.session_id}
        client={client}
        opened={session}
        onLeave={() => go("library")}
        onNext={() => void next()}
        onAgain={() => void open(session.comparison_id, session.reviewer, true)}
      />
    );
  } else if (page === "results") {
    body = <ResultsView client={client} onBack={() => go("library")} />;
  } else if (listener === null) {
    body = null;
  } else if (page === "library") {
    body = (
      <ReviewHome
        client={client}
        rows={rows}
        canRender={canRender}
        locked={!listener}
        onOpen={(id) => void open(id, listener)}
        onMade={() => void load(listener)}
      />
    );
  } else if (listener) {
    body = (
      <DuelRoom
        key={listener}
        client={client}
        listener={listener}
        onQueue={setDuels}
      />
    );
  }
  const left = (rows ?? []).filter(
    (row) => row.available && (row.status === "new" || row.status === "draft"),
  );
  return (
    <div className={arena.shell}>
      <ArenaHeader
        page={session ? "library" : page}
        listener={listener ?? ""}
        today={listener ? (duels?.today ?? null) : null}
        duelsLeft={duels && duels.total - duels.answered}
        comparisonsLeft={left.length}
        onPage={go}
        onChangeListener={() => {
          go("arena");
          setListener("");
        }}
      />
      {problem && (
        <p className={arena.notice} role="alert">
          {problem}{" "}
          {!session && (
            <button type="button" onClick={() => void load(listener ?? "")}>
              Try again
            </button>
          )}
        </p>
      )}
      {listener === "" && page !== "results" && !session && (
        <div className={`${styles.page} ${arena.welcome}`}>
          {page === "arena" && (
            <>
              <h1>Transition Arena</h1>
              <p>
                Two versions of one transition, and you say which is better. You
                don’t see how they differ until you’ve answered. Your answers
                stay on this computer, and the DJ learns your taste from them.
              </p>
            </>
          )}
          <ListenerForm onDone={choose} />
        </div>
      )}
      {session || page !== "arena" ? (
        <div className={styles.page}>{body}</div>
      ) : (
        body
      )}
    </div>
  );
}
