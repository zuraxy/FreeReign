import {
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { describe, expect, it } from "vitest";
import { RouteDJApp } from "@/components/route-dj/RouteDJApp";
import { MockMusicEngine } from "@/lib/music-engine/MockMusicEngine";

const renderApp = () => {
  const engine = new MockMusicEngine({ delayScale: 0 });
  const user = userEvent.setup();
  render(<RouteDJApp engine={engine} />);
  return { engine, user };
};

const waitForInitialSession = () =>
  screen.findByRole("article", {
    name: /Centered current track: Golden Horizon by Solar Drift/i,
  });

describe("RouteDJApp behavior", () => {
  it("renders the initial session and all eight candidates", async () => {
    renderApp();
    await waitForInitialSession();

    expect(screen.getByText("Route DJ")).toBeInTheDocument();
    expect(screen.getByLabelText("Current music route")).toBeInTheDocument();
    expect(screen.getAllByRole("button", { name: /^Select /i })).toHaveLength(
      8,
    );
    expect(screen.getByRole("button", { name: /Wildcard/i })).toBeEnabled();
  });

  it("selects and queues a recommendation", async () => {
    const { engine, user } = renderApp();
    await waitForInitialSession();
    const session = await engine.getInitialSession();
    const candidate = session.candidates[0];

    await user.click(
      screen.getByRole("button", {
        name: new RegExp(`Select ${candidate.track.title}`, "i"),
      }),
    );
    await user.click(screen.getByRole("button", { name: "Queue next" }));

    expect(
      await screen.findByRole("article", {
        name: new RegExp(`queued track: ${candidate.track.title}`, "i"),
      }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Queued" })).toBeDisabled();
  });

  it("selects a deterministic wildcard without immediately advancing", async () => {
    const { user } = renderApp();
    await waitForInitialSession();

    await user.click(screen.getByRole("button", { name: /Wildcard/i }));

    expect(
      await screen.findByText(/Surprise route selected:/i),
    ).toBeInTheDocument();
    expect(
      screen.getByRole("article", {
        name: /Centered current track: Golden Horizon by Solar Drift/i,
      }),
    ).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Queue next" })).toBeEnabled();
  });

  it("toggles play and pause", async () => {
    const { user } = renderApp();
    await waitForInitialSession();

    await user.click(screen.getByRole("button", { name: "Play" }));
    expect(
      await screen.findByRole("button", { name: "Pause" }),
    ).toHaveAttribute("aria-pressed", "true");

    await user.click(screen.getByRole("button", { name: "Pause" }));
    expect(await screen.findByRole("button", { name: "Play" })).toHaveAttribute(
      "aria-pressed",
      "false",
    );
  });

  it("advances the first queued track", async () => {
    const { user } = renderApp();
    await waitForInitialSession();

    await user.click(screen.getByRole("button", { name: "Next track" }));

    expect(
      await screen.findByRole("article", {
        name: /Centered current track: Nightfall by Azure Morn/i,
      }),
    ).toBeInTheDocument();
  });

  it("searches the mock library and adds a track", async () => {
    const { user } = renderApp();
    await waitForInitialSession();

    await user.click(screen.getByRole("button", { name: /Add next/i }));
    const dialog = await screen.findByRole("dialog", {
      name: /Add a track next/i,
    });
    const search = within(dialog).getByRole("searchbox");
    await user.type(search, "Kinetic Orchid");
    const addButton = await within(dialog).findByRole("button", {
      name: "Add Kinetic Orchid",
    });
    await user.click(addButton);

    await waitFor(() =>
      expect(
        within(dialog).getByRole("button", {
          name: "Already on route Kinetic Orchid",
        }),
      ).toBeDisabled(),
    );
  });

  it("shows an empty Add Next search state", async () => {
    const { user } = renderApp();
    await waitForInitialSession();
    await user.click(screen.getByRole("button", { name: /Add next/i }));
    const dialog = await screen.findByRole("dialog", {
      name: /Add a track next/i,
    });

    await user.type(within(dialog).getByRole("searchbox"), "zzzz-no-track");

    expect(await within(dialog).findByText("No tracks found")).toBeVisible();
  });

  it("drops a playback tick that resolves after the route advanced (WEB-4)", async () => {
    const pendingSeeks: Array<() => void> = [];
    class SlowSeekEngine extends MockMusicEngine {
      override async seek(positionSeconds: number) {
        const playback = await super.seek(positionSeconds);
        await new Promise<void>((resolve) => pendingSeeks.push(resolve));
        return { ...playback, positionSeconds: 99 };
      }
    }
    const engine = new SlowSeekEngine({ delayScale: 0 });
    const user = userEvent.setup();
    render(<RouteDJApp engine={engine} />);
    await waitForInitialSession();

    await user.click(screen.getByRole("button", { name: "Play" }));
    await waitFor(() => expect(pendingSeeks.length).toBe(1), {
      timeout: 2500,
    });
    await user.click(screen.getByRole("button", { name: "Next track" }));
    await screen.findByRole("article", {
      name: /Centered current track: Nightfall by Azure Morn/i,
    });

    pendingSeeks.splice(0).forEach((resolve) => resolve());
    await new Promise((resolve) => setTimeout(resolve, 50));
    expect(
      screen.getByRole("slider", { name: "Seek through current track" }),
    ).toHaveValue("0");
  });

  it("keeps ticking when the engine reports an unchanged position (ENG-007)", async () => {
    let seeks = 0;
    class StalledEngine extends MockMusicEngine {
      override async seek(positionSeconds: number) {
        seeks += 1;
        const playback = await super.seek(positionSeconds);
        return { ...playback, positionSeconds: 0 }; // e.g. audio buffering, or B not in yet
      }
    }
    const engine = new StalledEngine({ delayScale: 0 });
    const user = userEvent.setup();
    render(<RouteDJApp engine={engine} />);
    await waitForInitialSession();

    await user.click(screen.getByRole("button", { name: "Play" }));
    await waitFor(() => expect(seeks).toBeGreaterThanOrEqual(3), {
      timeout: 4500,
    });
  });

  it("never lets a tick from before a user seek move playback back (ENG-007)", async () => {
    const calls: number[] = [];
    let release: (() => void) | null = null;
    class RacingEngine extends MockMusicEngine {
      override async seek(positionSeconds: number) {
        calls.push(positionSeconds);
        if (calls.length === 1) {
          await new Promise<void>((resolve) => (release = resolve));
        }
        return super.seek(positionSeconds);
      }
    }
    const engine = new RacingEngine({ delayScale: 0 });
    const user = userEvent.setup();
    render(<RouteDJApp engine={engine} />);
    await waitForInitialSession();

    await user.click(screen.getByRole("button", { name: "Play" }));
    await waitFor(() => expect(calls.length).toBe(1), { timeout: 2500 });
    fireEvent.change(
      screen.getByRole("slider", { name: "Seek through current track" }),
      { target: { value: "100" } },
    );
    await new Promise((resolve) => setTimeout(resolve, 50)); // the user seek lands first
    (release as (() => void) | null)?.();
    await waitFor(() => expect(calls.length).toBeGreaterThanOrEqual(3), {
      timeout: 3500,
    });
    const userSeek = calls.indexOf(100);
    expect(userSeek).toBeGreaterThan(0);
    expect(calls.slice(userSeek).every((p) => p >= 100 && p <= 104)).toBe(true);
  });

  it("drops a tick issued while a user seek is in flight (ENG-007)", async () => {
    const calls: number[] = [];
    let release: (() => void) | null = null;
    class SlowUserSeekEngine extends MockMusicEngine {
      override async seek(positionSeconds: number) {
        calls.push(positionSeconds);
        if (positionSeconds === 100) {
          await new Promise<void>((resolve) => (release = resolve));
        }
        return super.seek(positionSeconds);
      }
    }
    const engine = new SlowUserSeekEngine({ delayScale: 0 });
    const user = userEvent.setup();
    render(<RouteDJApp engine={engine} />);
    await waitForInitialSession();

    await user.click(screen.getByRole("button", { name: "Play" }));
    await waitFor(() => expect(calls.length).toBe(1), { timeout: 2500 });
    fireEvent.change(
      screen.getByRole("slider", { name: "Seek through current track" }),
      { target: { value: "100" } },
    );
    await new Promise((resolve) => setTimeout(resolve, 1600)); // a tick fires meanwhile
    (release as (() => void) | null)?.();
    await waitFor(() => expect(calls.length).toBeGreaterThanOrEqual(3), {
      timeout: 3500,
    });
    const userSeek = calls.indexOf(100);
    expect(calls.slice(userSeek).every((p) => p >= 100 && p <= 104)).toBe(true);
  }, 10000);

  it("runs route commands one at a time (WEB-4)", async () => {
    let running = 0;
    let maxRunning = 0;
    const track = async <T,>(work: () => Promise<T>) => {
      running += 1;
      maxRunning = Math.max(maxRunning, running);
      try {
        await new Promise((resolve) => setTimeout(resolve, 30));
        return await work();
      } finally {
        running -= 1;
      }
    };
    class CountingEngine extends MockMusicEngine {
      override advanceToNextTrack() {
        return track(() => super.advanceToNextTrack());
      }
    }
    const engine = new CountingEngine({ delayScale: 0 });
    render(<RouteDJApp engine={engine} />);
    await waitForInitialSession();

    const next = screen.getByRole("button", { name: "Next track" });
    fireEvent.click(next);
    fireEvent.click(next);
    await screen.findByRole(
      "article",
      { name: /Centered current track: Floating Point/i },
      { timeout: 2000 },
    );
    expect(maxRunning).toBe(1);
  });

  it("resets the demo from the more menu", async () => {
    const { user } = renderApp();
    await waitForInitialSession();
    await user.click(screen.getByRole("button", { name: "Next track" }));
    await screen.findByRole("article", {
      name: /Centered current track: Nightfall by Azure Morn/i,
    });

    await user.click(
      screen.getByRole("button", { name: "More prototype actions" }),
    );
    await user.click(screen.getByRole("menuitem", { name: "Reset demo" }));

    expect(
      await screen.findByRole("article", {
        name: /Centered current track: Golden Horizon by Solar Drift/i,
      }),
    ).toBeInTheDocument();
  });
});
