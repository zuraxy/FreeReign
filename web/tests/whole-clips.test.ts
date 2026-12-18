import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ReviewPlayer } from "@/lib/review/player";

/** A server that can't send a part of a file: a page can't seek in what it streams from one. */
const reply = vi.fn();

beforeEach(() => {
  reply.mockReset();
  vi.stubGlobal("fetch", reply);
  URL.createObjectURL = vi.fn(() => "blob:clip");
  URL.revokeObjectURL = vi.fn();
  vi.spyOn(HTMLMediaElement.prototype, "play").mockResolvedValue(undefined);
  vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(() => {});
  vi.spyOn(HTMLMediaElement.prototype, "load").mockImplementation(() => {});
});
afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

function make(whole: boolean) {
  const audio = new Audio();
  const player = new ReviewPlayer({
    clips: [{ arm: "left", url: "http://127.0.0.1/a.mp3" }],
    durationMs: 30000,
    eventMs: 15000,
    start: { active: "left", position_ms: 0 },
    onChange: () => {},
    onStretch: () => {},
    onRest: () => {},
    createAudio: () => audio,
    whole,
  });
  return { audio, player };
}

describe("clips of a listening pack", () => {
  it("are loaded whole before they play, from where the listener is by then", async () => {
    let arrive: (value: unknown) => void = () => {};
    reply.mockReturnValue(new Promise((resolve) => (arrive = resolve)));
    const { audio, player } = make(true);
    const started = player.play("left");
    expect(audio.play).not.toHaveBeenCalled();
    player.seek(9000);
    arrive({ ok: true, blob: async () => new Blob(["x"]) });
    await started;
    expect(audio.src).toBe("blob:clip");
    expect(audio.currentTime).toBe(9);
    expect(audio.play).toHaveBeenCalledTimes(1);
    player.dispose();
    expect(URL.revokeObjectURL).toHaveBeenCalledWith("blob:clip");
  });

  it("play from their address where loading them whole isn't possible", async () => {
    reply.mockRejectedValue(new TypeError("no"));
    const { audio, player } = make(true);
    await player.play("left");
    expect(audio.src).toBe("http://127.0.0.1/a.mp3");
    player.dispose();
  });

  it("play from their address on a page that doesn't allow blobs", async () => {
    reply.mockResolvedValue({ ok: true, blob: async () => new Blob(["x"]) });
    const { audio, player } = make(true);
    await player.play("left");
    audio.dispatchEvent(new Event("error"));
    expect(audio.src).toBe("http://127.0.0.1/a.mp3");
    expect(player.view.broken).toEqual([]);
    player.dispose();
  });

  it("are streamed from the engine, which can send parts", () => {
    const { audio, player } = make(false);
    expect(reply).not.toHaveBeenCalled();
    expect(audio.src).toBe("http://127.0.0.1/a.mp3");
    player.dispose();
  });
});
