import { describe, expect, it } from "vitest";
import { ApiMusicEngine } from "@/lib/music-engine/ApiMusicEngine";
import type { ApiNext, ApiTrack } from "@/lib/music-engine/api/mapping";
import type {
  ClockReading,
  PlayerTransition,
  RoutePlayer,
} from "@/lib/music-engine/api/player";

const track = (id: string, energy = 50): ApiTrack => ({
  id,
  title: `Song ${id}`,
  artist: "Artist",
  album: "",
  duration_s: 240,
  bpm: 124,
  camelot: "8A",
  key_confidence: 0.1,
  lufs: -8,
  energy,
  scene: "international",
  mixed_language: false,
});

const LIBRARY = ["A", "B", "C", "D", "E", "F", "G", "H", "I", "J"].map(
  (id, i) => track(id, 10 + i * 8),
);

const nextFor = (id: string): ApiNext[] =>
  LIBRARY.filter((t) => t.id !== id).map((t, i) => ({
    track: t,
    plan: {
      plan_id: `${id}${t.id}`,
      move: "echo_out",
      score: 0.9 - i * 0.01,
      why: `Echo out into ${t.id}.`,
      components: { tempo: 0.9, key: 0.9 },
      bpm_gap_pct: 0,
      tempo_fold: 1,
      camelot_distance: 0,
      energy_delta_db: 0,
      exit_s: 200,
      entry_s: 0,
    },
  }));

const TRANSITION = {
  plan: {
    plan_id: "abc",
    move: "echo_out",
    why: "",
    exit: { bar: 100, time_s: 201 },
    entry: { bar: 0, time_s: 0.5 },
  },
  render: {
    a_until_s: 200,
    segment_s: 6,
    start_s: -1,
    b_from_s: 5.5,
    b_gain_db: 0,
  },
  a: track("A"),
  b: track("B"),
  a_url: "/api/audio/A",
  b_url: "/api/audio/B",
  segment_url: "/api/segments/abc",
};

function fakeFetch(log: string[], transitionStatus = 200) {
  return (async (input: RequestInfo | URL) => {
    const url = new URL(String(input));
    log.push(url.pathname + url.search);
    const json = (body: unknown, status = 200) =>
      new Response(JSON.stringify(body), { status });
    const next = url.pathname.match(/^\/api\/tracks\/(\w+)\/next$/);
    if (next) return json(nextFor(next[1]));
    if (url.pathname === "/api/tracks") return json(LIBRARY);
    const one = url.pathname.match(/^\/api\/tracks\/(\w+)$/);
    if (one) return json(LIBRARY.find((t) => t.id === one[1]));
    if (url.pathname === "/api/transition") {
      return transitionStatus === 200
        ? json(TRANSITION)
        : json({ detail: "OPM and non-OPM don't mix" }, transitionStatus);
    }
    return json({ detail: "not found" }, 404);
  }) as typeof fetch;
}

class FakePlayer implements RoutePlayer {
  now = 0;
  starts: Array<{
    key: string;
    position: number;
    transition: PlayerTransition | null;
    at?: number;
  }> = [];
  private clock: { key: string; ctx: number; pos: number } | null = null;
  private stopped: ClockReading | null = null;

  async load() {
    return 240;
  }
  async start(
    key: string,
    _url: string,
    position: number,
    transition: PlayerTransition | null,
    at?: number,
  ) {
    this.starts.push({ key, position, transition, at });
    this.clock = { key, ctx: at ?? this.now, pos: position };
    this.stopped = null;
  }
  contextTimeOf(position: number) {
    return this.clock ? this.clock.ctx + (position - this.clock.pos) : null;
  }
  reading() {
    if (this.stopped) return this.stopped;
    if (!this.clock) return null;
    return {
      key: this.clock.key,
      position: this.clock.pos + (this.now - this.clock.ctx),
    };
  }
  pause() {
    this.stopped = this.reading();
    this.clock = null;
    return this.stopped;
  }
  playing() {
    return this.clock !== null && !this.stopped;
  }
  setVolume() {}
}

const setup = (transitionStatus = 200) => {
  const log: string[] = [];
  const player = new FakePlayer();
  const engine = new ApiMusicEngine({
    baseUrl: "http://engine.test",
    fetcher: fakeFetch(log, transitionStatus),
    player,
    startTrackId: "A",
  });
  return { engine, player, log };
};

describe("ApiMusicEngine (ENG-007)", () => {
  it("starts a session with eight plan-gated candidates", async () => {
    const { engine } = setup();
    const session = await engine.getInitialSession();
    expect(session.currentTrack.id).toBe("A");
    expect(session.candidates).toHaveLength(8);
    expect(session.candidates.map((c) => c.track.id)).not.toContain("A");
    expect(session.playback.status).toBe("paused");
  });

  it("prepares a transition after the current position and schedules it", async () => {
    const { engine, player, log } = setup();
    await engine.getInitialSession();
    await engine.seek(150);
    await engine.play();
    player.now = 10;
    await engine.queueTrack("B");
    const state = await engine.prepareNextTrack();

    expect(state.status).toBe("ready");
    expect(log.find((l) => l.startsWith("/api/transition"))).toContain(
      "after_s=160.00",
    );
    const last = player.starts[player.starts.length - 1];
    expect(last.key).toBe("A");
    expect(last.transition?.timing).toEqual({
      aUntil: 200,
      segmentLength: 6,
      bDownbeatInSegment: 1,
      bFrom: 5.5,
    });
  });

  it("treats the controller's one-second seeks as clock ticks", async () => {
    const { engine, player } = setup();
    await engine.getInitialSession();
    await engine.seek(100);
    await engine.play();
    player.now = 3;
    const starts = player.starts.length;
    const playback = await engine.seek(102); // the controller's own count, 1 s behind
    expect(playback.positionSeconds).toBe(103);
    expect(player.starts.length).toBe(starts);
    await engine.seek(30); // a real seek
    expect(player.starts.length).toBe(starts + 1);
  });

  it("reports the end of A when B takes over, then advances without restarting audio", async () => {
    const { engine, player } = setup();
    await engine.getInitialSession();
    await engine.seek(150);
    await engine.play();
    await engine.queueTrack("B");
    await engine.prepareNextTrack();

    player.now = 51.5; // A's clock at 201.5: B's downbeat (201) has sounded
    expect((await engine.seek(200)).positionSeconds).toBe(240);
    const starts = player.starts.length;
    const session = await engine.advanceToNextTrack();
    expect(session.currentTrack.id).toBe("B");
    expect(player.starts.length).toBe(starts); // the scheduled audio carries on
    expect(session.history.map((h) => h.track.id)).toEqual(["A"]);
    // B's position: 5.5 at A's 206 (end of the segment), so 1 s earlier at 201.5... = 1.0
    expect(session.playback.positionSeconds).toBeCloseTo(1.0, 5);
  });

  it("jumps into the segment when Next is pressed early", async () => {
    const { engine, player } = setup();
    await engine.getInitialSession();
    await engine.seek(20);
    await engine.play();
    await engine.queueTrack("B");
    await engine.prepareNextTrack();
    await engine.advanceToNextTrack();
    const jump = player.starts[player.starts.length - 1];
    expect(jump.key).toBe("A");
    expect(jump.position).toBe(200);
    expect(jump.transition).not.toBeNull();
  });

  it("shows a refused transition and cuts straight to B on advance", async () => {
    const { engine, player } = setup(409);
    await engine.getInitialSession();
    await engine.play();
    await engine.queueTrack("B");
    const state = await engine.prepareNextTrack();
    expect(state).toMatchObject({
      status: "error",
      message: "OPM and non-OPM don't mix",
    });
    await engine.advanceToNextTrack();
    const last = player.starts[player.starts.length - 1];
    expect(last).toMatchObject({ key: "B", position: 0, transition: null });
  });
});

describe("createMusicEngine", () => {
  it("uses the mock unless the api flag is set", async () => {
    const { createMusicEngine } =
      await import("@/lib/music-engine/createMusicEngine");
    const { MockMusicEngine } =
      await import("@/lib/music-engine/MockMusicEngine");
    expect(createMusicEngine({})).toBeInstanceOf(MockMusicEngine);
    expect(createMusicEngine({ NEXT_PUBLIC_RDJ_ENGINE: "api" })).toBeInstanceOf(
      ApiMusicEngine,
    );
  });
});
