"use client";

import {
  useCallback,
  useEffect,
  useMemo,
  useReducer,
  useRef,
  useState,
} from "react";
import { AlertTriangle, LoaderCircle, RotateCcw } from "lucide-react";
import { createCommandQueue } from "@/lib/music-engine/commandQueue";
import type { MusicEngine } from "@/lib/music-engine/MusicEngine";
import { createMusicEngine } from "@/lib/music-engine/createMusicEngine";
import type { PlaybackState, RouteMode } from "@/lib/music-engine/types";
import { createLoadingState, routeDJReducer } from "@/lib/route-dj/reducer";
import { getSelectedCandidate, serializeRoute } from "@/lib/route-dj/selectors";
import { AddNextPanel } from "@/components/route-dj/AddNextPanel";
import { KeyboardHelp } from "@/components/route-dj/KeyboardHelp";
import { PlayerBar } from "@/components/route-dj/PlayerBar";
import { RecommendationCanvas } from "@/components/route-dj/RecommendationCanvas";
import { RouteHeader } from "@/components/route-dj/RouteHeader";
import { StatusToast } from "@/components/route-dj/StatusToast";

interface RouteDJAppProps {
  engine?: MusicEngine;
}

const focusAddNextButton = () => {
  window.setTimeout(
    () => document.getElementById("add-next-button")?.focus(),
    20,
  );
};

export function RouteDJApp({ engine: suppliedEngine }: RouteDJAppProps) {
  const engine = useMemo(
    () => suppliedEngine ?? createMusicEngine(),
    [suppliedEngine],
  );
  const [state, dispatch] = useReducer(
    routeDJReducer,
    undefined,
    createLoadingState,
  );
  const [addNextOpen, setAddNextOpen] = useState(false);
  const [keyboardOpen, setKeyboardOpen] = useState(false);
  const [wildcardLoading, setWildcardLoading] = useState(false);
  // WEB-4: route commands run one at a time; playback results carry the route epoch they
  // were issued in and are dropped if the route changed before they came back.
  const commands = useMemo(() => createCommandQueue(), []);
  const routeEpoch = useRef(0);
  // Clock ticks and user seeks run one at a time in their own queue (route commands can take
  // seconds while a transition renders, and ticks must not wait for them). A user seek bumps
  // the epoch when issued and when done, so a tick issued before or during it neither
  // reaches the engine nor lands afterwards.
  const playbackCommands = useMemo(() => createCommandQueue(), []);
  const seekTo = useCallback(
    (position: number) => {
      routeEpoch.current += 1; // ticks issued before this seek
      void playbackCommands
        .run(async () => {
          const playback = await engine.seek(position);
          routeEpoch.current += 1; // ticks issued while it ran
          return playback;
        })
        .then((playback) => dispatch({ type: "playbackUpdated", playback }));
    },
    [engine, playbackCommands],
  );
  const changeRoute = useCallback(
    <T,>(change: () => Promise<T>) =>
      commands.run(async () => {
        routeEpoch.current += 1;
        try {
          return await change();
        } finally {
          routeEpoch.current += 1;
        }
      }),
    [commands],
  );

  const loadSession = useCallback(async () => {
    try {
      const session = await changeRoute(() => engine.getInitialSession());
      dispatch({ type: "sessionLoaded", session });
    } catch (error) {
      dispatch({
        type: "sessionFailed",
        message:
          error instanceof Error
            ? error.message
            : "The mock route could not be loaded",
      });
    }
  }, [changeRoute, engine]);

  useEffect(() => {
    void loadSession();
  }, [loadSession]);

  useEffect(() => {
    if (!state.toast) return;
    const timer = window.setTimeout(
      () => dispatch({ type: "toast", message: null }),
      2600,
    );
    return () => window.clearTimeout(timer);
  }, [state.toast]);

  const handleAdvance = useCallback(async () => {
    if (state.queue.length === 0) {
      dispatch({
        type: "toast",
        message: "Queue a track to continue the route",
      });
      return;
    }
    dispatch({ type: "recommendationsLoading" });
    try {
      const session = await changeRoute(() => engine.advanceToNextTrack());
      dispatch({
        type: "routeAdvanced",
        session,
        message: `${session.currentTrack.title} is now at the center`,
      });
    } catch (error) {
      dispatch({
        type: "sessionFailed",
        message:
          error instanceof Error
            ? error.message
            : "Could not advance the route",
      });
    }
  }, [changeRoute, engine, state.queue.length]);

  // One tick a second while playing. It re-arms on every playback result (a new object even
  // when the position is unchanged, as a real engine can report while audio stalls), so the
  // loop never stops on a repeated position.
  useEffect(() => {
    if (state.playback.status !== "playing") return;
    const timer = window.setTimeout(() => {
      const epoch = routeEpoch.current;
      const current = (playback: PlaybackState | null) => {
        if (playback && epoch === routeEpoch.current) {
          dispatch({ type: "playbackUpdated", playback });
        }
      };
      const tick = (position: number) =>
        playbackCommands.run(async () =>
          epoch === routeEpoch.current ? engine.seek(position) : null,
        );
      const nextPosition = state.playback.positionSeconds + 1;
      if (nextPosition >= state.currentTrack.durationSeconds) {
        if (state.queue.length > 0) {
          void handleAdvance();
        } else {
          void tick(state.currentTrack.durationSeconds)
            .then((playback) => (playback ? engine.pause() : null))
            .then(current);
        }
        return;
      }
      void tick(nextPosition).then(current);
    }, 1000);
    return () => window.clearTimeout(timer);
  }, [
    engine,
    handleAdvance,
    playbackCommands,
    state.currentTrack.durationSeconds,
    state.playback,
    state.queue.length,
  ]);

  const handleQueue = useCallback(
    async (
      trackId: string,
      source: "recommendation" | "library" | "wildcard" = "recommendation",
    ) => {
      try {
        await commands.run(async () => {
          const result = await engine.queueTrack(trackId, source);
          dispatch({
            type: "queueUpdated",
            queue: result.queue,
            message: result.message,
          });
          if (result.added) {
            dispatch({
              type: "transitionUpdated",
              transition: {
                status: "preparing",
                trackId,
                message: "Preparing the next mock transition",
              },
            });
            const transition = await engine.prepareNextTrack();
            dispatch({ type: "transitionUpdated", transition });
          }
        });
      } catch (error) {
        dispatch({
          type: "transitionUpdated",
          transition: {
            status: "error",
            message:
              error instanceof Error
                ? error.message
                : "The mock transition could not be prepared",
          },
        });
        dispatch({
          type: "toast",
          message:
            error instanceof Error
              ? error.message
              : "Could not update the queue",
        });
      }
    },
    [commands, engine],
  );

  const handleRemove = async (trackId: string) => {
    const result = await commands.run(() => engine.removeQueuedTrack(trackId));
    dispatch({
      type: "queueUpdated",
      queue: result.queue,
      message: result.message,
    });
  };

  const handleMove = async (
    trackId: string,
    direction: "earlier" | "later",
  ) => {
    const result = await commands.run(() =>
      engine.reorderQueuedTrack(trackId, direction),
    );
    dispatch({
      type: "queueUpdated",
      queue: result.queue,
      message: result.message,
    });
  };

  const handleWildcard = useCallback(async () => {
    setWildcardLoading(true);
    try {
      const candidate = await commands.run(() => engine.selectWildcard());
      dispatch({ type: "focusCandidate", trackId: candidate.track.id });
      dispatch({ type: "selectCandidate", trackId: candidate.track.id });
      dispatch({
        type: "toast",
        message: `Surprise route selected: ${candidate.track.title}`,
      });
      window.setTimeout(
        () =>
          document.getElementById(`candidate-${candidate.track.id}`)?.focus(),
        30,
      );
    } finally {
      setWildcardLoading(false);
    }
  }, [commands, engine]);

  const handleTogglePlayback = useCallback(async () => {
    const playback =
      state.playback.status === "playing"
        ? await engine.pause()
        : await engine.play();
    dispatch({ type: "playbackUpdated", playback });
  }, [engine, state.playback.status]);

  const handlePrevious = async () => {
    const session = await changeRoute(() => engine.returnToPreviousTrack());
    dispatch({
      type: "routeAdvanced",
      session,
      message: `${session.currentTrack.title} returned to the center`,
    });
  };

  const handleReset = async () => {
    const session = await changeRoute(() => engine.reset());
    dispatch({
      type: "routeAdvanced",
      session,
      message: "Demo route reset",
    });
  };

  const handleSearch = useCallback(
    (query: string) => engine.searchLibrary(query),
    [engine],
  );

  const handleExport = () => {
    const data = serializeRoute(state);
    const blob = new Blob([JSON.stringify(data, null, 2)], {
      type: "application/json",
    });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `route-dj-${state.currentTrack.id}.json`;
    anchor.click();
    URL.revokeObjectURL(url);
    dispatch({ type: "toast", message: "Mock route exported as JSON" });
  };

  useEffect(() => {
    const handleKeyboard = (event: KeyboardEvent) => {
      const target = event.target as HTMLElement;
      const tagName = target.tagName;
      const isEditing =
        tagName === "INPUT" ||
        tagName === "TEXTAREA" ||
        tagName === "SELECT" ||
        target.isContentEditable;
      const isInteractive =
        isEditing || tagName === "BUTTON" || tagName === "A";

      if (event.key === "?") {
        if (!isEditing) {
          event.preventDefault();
          setKeyboardOpen(true);
        }
        return;
      }
      if (addNextOpen || keyboardOpen || isEditing) return;

      if (event.key === "ArrowLeft" || event.key === "ArrowRight") {
        event.preventDefault();
        const currentId =
          state.focusedCandidateId ??
          state.selectedCandidateId ??
          state.candidates[0]?.track.id;
        const currentIndex = state.candidates.findIndex(
          (candidate) => candidate.track.id === currentId,
        );
        const delta = event.key === "ArrowRight" ? 1 : -1;
        const nextIndex =
          (currentIndex + delta + state.candidates.length) %
          state.candidates.length;
        const next = state.candidates[nextIndex];
        if (next) {
          dispatch({ type: "focusCandidate", trackId: next.track.id });
          document.getElementById(`candidate-${next.track.id}`)?.focus();
        }
      } else if (event.key === "Enter" && !isInteractive) {
        if (state.focusedCandidateId) {
          dispatch({
            type: "selectCandidate",
            trackId: state.focusedCandidateId,
          });
        }
      } else if (event.key.toLowerCase() === "q" && !isEditing) {
        const selected = getSelectedCandidate(state);
        if (selected) {
          event.preventDefault();
          void handleQueue(selected.track.id);
        }
      } else if (event.key === " " && !isInteractive) {
        event.preventDefault();
        void handleTogglePlayback();
      }
    };
    document.addEventListener("keydown", handleKeyboard);
    return () => document.removeEventListener("keydown", handleKeyboard);
  }, [addNextOpen, handleQueue, handleTogglePlayback, keyboardOpen, state]);

  if (state.sessionStatus === "loading") {
    return (
      <main className="app-state" aria-live="polite">
        <LoaderCircle className="spin" size={28} />
        <strong>Mapping your first route</strong>
        <span>Loading deterministic recommendations…</span>
      </main>
    );
  }

  if (state.sessionStatus === "error") {
    return (
      <main className="app-state app-state--error">
        <AlertTriangle size={28} />
        <strong>The mock route paused unexpectedly</strong>
        <span>{state.error}</span>
        <button type="button" onClick={() => void loadSession()}>
          <RotateCcw size={15} />
          Retry demo
        </button>
      </main>
    );
  }

  return (
    <div className="route-dj-app">
      <RouteHeader
        history={state.history}
        currentTrack={state.currentTrack}
        queue={state.queue}
        onAddNext={() => setAddNextOpen(true)}
        onRemove={(trackId) => void handleRemove(trackId)}
        onMove={(trackId, direction) => void handleMove(trackId, direction)}
        onExport={handleExport}
        onReset={() => void handleReset()}
        onToggleDebug={() => dispatch({ type: "toggleDebug" })}
        onShowKeyboard={() => setKeyboardOpen(true)}
      />
      <RecommendationCanvas
        state={state}
        onFocusCandidate={(trackId) =>
          dispatch({ type: "focusCandidate", trackId })
        }
        onSelectCandidate={(trackId) =>
          dispatch({ type: "selectCandidate", trackId })
        }
        onQueueCandidate={(trackId) => void handleQueue(trackId)}
        onWildcard={() => void handleWildcard()}
        wildcardLoading={wildcardLoading}
      />
      <PlayerBar
        track={state.currentTrack}
        playback={state.playback}
        hasPrevious={state.history.length > 0}
        hasNext={state.queue.length > 0}
        onTogglePlayback={() => void handleTogglePlayback()}
        onPrevious={() => void handlePrevious()}
        onNext={() => void handleAdvance()}
        onSeek={seekTo}
        onVolume={(volume) =>
          void engine
            .setVolume(volume)
            .then((playback) => dispatch({ type: "playbackUpdated", playback }))
        }
        onRouteMode={(routeMode: RouteMode) =>
          void engine
            .setRouteMode(routeMode)
            .then((playback) => dispatch({ type: "playbackUpdated", playback }))
        }
      />
      <AddNextPanel
        open={addNextOpen}
        queuedTrackIds={new Set(state.queue.map((item) => item.track.id))}
        currentTrackId={state.currentTrack.id}
        onClose={() => {
          setAddNextOpen(false);
          focusAddNextButton();
        }}
        onSearch={handleSearch}
        onAdd={(trackId) => handleQueue(trackId, "library")}
      />
      <KeyboardHelp
        open={keyboardOpen}
        onClose={() => {
          setKeyboardOpen(false);
          window.setTimeout(
            () => document.getElementById("more-actions-button")?.focus(),
            20,
          );
        }}
      />
      <StatusToast message={state.toast} />
    </div>
  );
}
