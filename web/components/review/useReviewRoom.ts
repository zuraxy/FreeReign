"use client";

import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { Outbox, type OutboxView } from "@/lib/review/outbox";
import { ReviewPlayer, type PlayerView } from "@/lib/review/player";
import type { ReviewAction, ReviewClient, Session } from "@/lib/review/types";

/** One review: its saved state, its unsaved changes and its player. */
export function useReviewRoom(client: ReviewClient, opened: Session) {
  const first = opened.arms.find((arm) => arm.suggested_first)?.arm ?? null;
  const [view, setView] = useState<OutboxView>({
    session: opened,
    save: "saved",
    notice: null,
  });
  const [player, setPlayer] = useState<PlayerView>({
    active: opened.state.active ?? first,
    playing: false,
    position_ms: opened.state.position_ms,
    loop: false,
    broken: [],
  });
  const outbox = useRef<Outbox | null>(null);
  const audio = useRef<ReviewPlayer | null>(null);

  useEffect(() => {
    const storage = typeof window === "undefined" ? null : window.localStorage;
    const box = new Outbox(client, opened, setView, storage);
    const sound = new ReviewPlayer({
      clips: opened.arms.flatMap((arm) => {
        const url = client.mediaUrl(arm);
        return arm.available && url ? [{ arm: arm.arm, url }] : [];
      }),
      durationMs: opened.duration_ms,
      eventMs: opened.event_ms,
      // Where they left off. Playback never starts by itself.
      start: {
        active: opened.state.active ?? first,
        position_ms: opened.state.position_ms,
      },
      onChange: setPlayer,
      onStretch: (stretch) => box.add({ type: "play_interval", ...stretch }),
      onRest: (arm, atMs) =>
        box.add({
          type: "position_changed",
          arm,
          at_ms: Math.min(Math.round(atMs), opened.duration_ms),
        }),
    });
    outbox.current = box;
    audio.current = sound;
    const leaving = () => sound.flush();
    const online = () => box.retryNow();
    window.addEventListener("pagehide", leaving);
    window.addEventListener("online", online);
    return () => {
      window.removeEventListener("pagehide", leaving);
      window.removeEventListener("online", online);
      sound.dispose();
      box.close();
    };
  }, [client, opened, first]);

  const act = useCallback(
    (action: ReviewAction) => outbox.current?.add(action),
    [],
  );
  const controls = useMemo(
    () => ({
      play: (arm: string) => void audio.current?.play(arm),
      toggle: (arm?: string) => audio.current?.toggle(arm),
      pause: () => audio.current?.pause(),
      seek: (ms: number) => audio.current?.seek(ms),
      setLoop: (on: boolean) => audio.current?.setLoop(on),
      retry: () => outbox.current?.retryNow(),
    }),
    [],
  );
  return { view, player, act, controls };
}
