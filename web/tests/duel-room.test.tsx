import {
  act,
  cleanup,
  fireEvent,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { DuelRoom } from "@/components/review/DuelRoom";
import { ReviewApp } from "@/components/review/ReviewApp";
import type { DuelVote } from "@/lib/review/types";
import { FakeReviewClient } from "@/tests/review-fake";

let client: FakeReviewClient;
let clock = 0;
const playing = new Set<HTMLMediaElement>();

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  playing.clear();
  clock = 0;
  client = new FakeReviewClient();
  vi.useFakeTimers({ shouldAdvanceTime: true, toFake: ["setInterval"] });
  vi.spyOn(performance, "now").mockImplementation(() => clock);
  vi.spyOn(HTMLMediaElement.prototype, "paused", "get").mockImplementation(
    function (this: HTMLMediaElement) {
      return !playing.has(this);
    },
  );
  vi.spyOn(HTMLMediaElement.prototype, "play").mockImplementation(
    async function (this: HTMLMediaElement) {
      playing.add(this);
    },
  );
  vi.spyOn(HTMLMediaElement.prototype, "pause").mockImplementation(function (
    this: HTMLMediaElement,
  ) {
    playing.delete(this);
  });
  vi.spyOn(HTMLMediaElement.prototype, "load").mockImplementation(() => {});
});
afterEach(() => {
  cleanup();
  vi.useRealTimers();
  vi.restoreAllMocks();
});

const button = (name: string | RegExp) => screen.getByRole("button", { name });
const enter = async () => {
  const user = userEvent.setup({ advanceTimers: vi.advanceTimersByTime });
  const view = render(
    <DuelRoom client={client} listener="ann" onQueue={() => {}} />,
  );
  await screen.findByRole("region", { name: "Transition A" });
  return { user, view };
};

/** The clip that is playing runs on for a while. */
async function run(seconds: number) {
  const [audio] = playing;
  for (let i = 0; i < seconds; i += 1) {
    await act(async () => {
      clock += 1000;
      audio!.currentTime += 1;
      vi.advanceTimersByTime(200);
    });
  }
}
async function hear(user: Awaited<ReturnType<typeof enter>>["user"]) {
  for (const side of ["A", "B"]) {
    await user.click(button(`Play ${side}`));
    await act(async () => {
      [...playing][0]!.currentTime = 0;
    });
    await run(29);
    await user.click(button(`Pause ${side}`));
  }
}

describe("DuelRoom", () => {
  it("takes an answer at any time", async () => {
    const { user } = await enter();
    expect(screen.getByText(/so your vote counts/)).toBeVisible();
    await user.click(button("B is better"));
    expect(await screen.findByText(/first to vote/)).toBeVisible();
    expect(client.votes[0]).toMatchObject({
      outcome: "right",
      played: { left: [], right: [] },
    });
  });

  it("sends what was really played with the answer", async () => {
    const { user } = await enter();
    expect(playing.size).toBe(0);
    await hear(user);
    expect(screen.queryByText(/so your vote counts/)).toBeNull();
    await user.click(button("Both are bad"));
    expect(await screen.findByText(/first to vote/)).toBeVisible();
    expect(button("Both are bad")).toHaveAttribute("aria-pressed", "true");
    expect(button("A is better")).toBeDisabled();
    expect(screen.queryByText(/%/)).toBeNull();
    const [vote] = client.votes;
    expect(vote).toMatchObject({
      reviewer: "ann",
      duel_id: "d1",
      outcome: "both_bad",
      first_play: "left",
    });
    expect(vote!.played.left[0]![1]).toBeGreaterThan(25000);
    expect(vote!.played.right[0]![1]).toBeGreaterThan(25000);
  });

  it("keeps what was heard across a refresh", async () => {
    const { user, view } = await enter();
    await hear(user);
    view.unmount();
    await enter();
    expect(screen.queryByText(/so your vote counts/)).toBeNull();
  });

  it("sees what is playing now as played", async () => {
    const { user } = await enter();
    await user.click(button("Play A"));
    await run(6);
    await user.click(button("Play B"));
    expect(screen.getByText(/so your vote counts/)).toBeVisible();
    await run(6);
    expect(screen.queryByText(/so your vote counts/)).toBeNull();
  });

  it("seeks on the waveform itself", async () => {
    const { user } = await enter();
    const waves = screen.getAllByRole("slider", { name: "Time in A" });
    expect(waves).toHaveLength(1);
    await user.click(button("Play A"));
    fireEvent.change(waves[0]!, { target: { value: "12000" } });
    expect([...playing][0]!.currentTime).toBe(12);
    fireEvent.keyDown(waves[0]!, { key: "ArrowRight" });
    expect([...playing][0]!.currentTime).toBe(17);
    fireEvent.keyDown(waves[0]!, { key: " " });
    expect(playing.size).toBe(0);
  });

  it("moves the waiting version without starting it", async () => {
    const { user } = await enter();
    const wave = screen.getByRole("slider", { name: "Time in B" });
    fireEvent.change(wave, { target: { value: "9000" } });
    expect(playing.size).toBe(0);
    expect(wave).toHaveValue("9000");
    await user.click(button("Play B"));
    expect([...playing][0]!.currentTime).toBe(9);
  });

  it("keeps notes on each version, before and after the answer", async () => {
    const { user } = await enter();
    const open = screen.getByText("Notes");
    expect(open.closest("details")).not.toHaveAttribute("open");
    await user.click(open);
    await user.type(screen.getByLabelText("Note on A"), "too early");
    await user.tab();
    await waitFor(() =>
      expect(client.notes.get("d1")).toEqual({
        left: "too early",
        right: "",
        both: "",
      }),
    );
    await user.click(button("B is better"));
    await screen.findByText(/first to vote/);
    await user.type(screen.getByLabelText("Anything else"), "wrong songs");
    await user.click(button("Next round"));
    await waitFor(() =>
      expect(client.notes.get("d1")).toEqual({
        left: "too early",
        right: "",
        both: "wrong songs",
      }),
    );
    expect(screen.getByLabelText("Note on A")).toHaveValue("");
    expect(screen.getByText("Notes").closest("details")).toHaveAttribute(
      "open",
    );
  });

  it("keeps a note that couldn't be sent, and sends it later", async () => {
    const { user, view } = await enter();
    client.offline = true;
    await user.click(screen.getByText("Notes"));
    await user.type(screen.getByLabelText("Note on B"), "loud");
    await user.tab();
    view.unmount();
    expect(client.notes.size).toBe(0);
    client.offline = false;
    await enter();
    expect(screen.getByLabelText("Note on B")).toHaveValue("loud");
    await waitFor(() => expect(client.notes.get("d1")?.right).toBe("loud"));
  });

  it("keeps an answer that couldn't be sent, and sends it once", async () => {
    const { user, view } = await enter();
    await hear(user);
    client.offline = true;
    await user.click(button("B is better"));
    expect(await screen.findByText(/Not saved yet/)).toBeVisible();
    expect(client.votes).toHaveLength(0);
    view.unmount();
    client.offline = false;
    render(<DuelRoom client={client} listener="ann" onQueue={() => {}} />);
    await waitFor(() => expect(client.votes).toHaveLength(1));
    expect(client.votes[0]!.outcome).toBe("right");
  });

  it("shows each version's own next song when they go to different songs", async () => {
    client.duels[0] = {
      ...client.duels[0]!,
      pair: { a: "Third Song", b: "Fifth Song or Sixth Song" },
      ends: {
        left: { track: "t5", b: "Fifth Song", song: null },
        right: {
          track: "t6",
          b: "Sixth Song",
          song: {
            title: "Sixth Song",
            artist: "Di",
            bpm: 120,
            camelot: "8A",
            genre: null,
          },
        },
      },
    };
    await enter();
    const a = screen.getByRole("region", { name: "Transition A" });
    const b = screen.getByRole("region", { name: "Transition B" });
    expect(within(a).getByText("Fifth Song")).toBeTruthy();
    expect(within(a).queryByText("Sixth Song")).toBeNull();
    expect(within(b).getByText("Sixth Song")).toBeTruthy();
    expect(within(b).getByText("Di")).toBeTruthy();
  });

  it("says nothing about the versions before the answer", async () => {
    await enter();
    expect(document.body.textContent).not.toMatch(
      /rule|cue|planner|repeat|blend|cut|bars|%/i,
    );
  });

  it("shows how everyone chose after the answer, then the next round", async () => {
    const side = { bars: 8, seconds: 15.5, leaves_s: 100, enters_s: 46 };
    client.crowd = {
      listeners: 4,
      both_good: 1,
      left: { ...side, technique: "Gradual blend", picks: 3 },
      right: { ...side, technique: "Straight cut", picks: 0, bars: 0.4 },
    };
    const { user } = await enter();
    expect(screen.getByText("Pair 1 of 2")).toBeVisible();
    await hear(user);
    await user.click(button("A is better"));
    const a = await screen.findByRole("region", { name: "Transition A" });
    expect(await within(a).findByText("75%")).toBeVisible();
    expect(within(a).getByText("Your vote")).toBeVisible();
    expect(within(a).getByText("Gradual blend")).toBeVisible();
    expect(within(a).getByText(/8 bars \(15.5 s\)/)).toBeVisible();
    const b = screen.getByRole("region", { name: "Transition B" });
    expect(within(b).getByText("0%")).toBeVisible();
    expect(within(b).getByText(/Under a bar/)).toBeVisible();
    expect(screen.getByText(/4 votes: 3 for A, 1 both good/)).toBeVisible();
    await user.click(button("Next round"));
    expect(screen.getByText("Pair 2 of 2")).toBeVisible();
    expect(button("A is better")).toBeEnabled();
  });

  it("starts each version from its beginning, and switches in place by key", async () => {
    const { user } = await enter();
    await user.click(button("Play A"));
    await run(5);
    await user.click(button("Play B"));
    expect([...playing][0]!.currentTime).toBe(0);
    await run(3);
    await user.keyboard("1");
    expect([...playing][0]!.getAttribute("src")).toMatch(/-l$/);
    expect([...playing][0]!.currentTime).toBe(3);
  });

  it("has one volume for both versions", async () => {
    await enter();
    const sliders = screen.getAllByRole("slider", { name: /Volume/ });
    fireEvent.change(sliders[0]!, { target: { value: "0.4" } });
    expect(sliders[1]).toHaveValue("0.4");
  });

  describe("a pair of the v4 study", () => {
    const ask = { direction: "hold", task: "Listen to the change." };
    const study = async () => {
      client.duels = client.duels.map((d) => ({ ...d, ask }));
      return enter();
    };

    it("asks what they would play before anything is sent or shown", async () => {
      const { user } = await study();
      expect(screen.getByText(/Listen to the change/)).toBeVisible();
      await user.click(button("B is better"));
      expect(client.votes).toEqual([]);
      expect(screen.queryByText(/Gradual blend|first to vote/)).toBeNull();
      const more = screen.getByRole("region", { name: "About your answer" });
      await user.click(within(more).getByRole("radio", { name: "Only B" }));
      await user.click(
        within(more).getByRole("checkbox", { name: "A: next song too early" }),
      );
      await user.click(within(more).getByRole("radio", { name: "Very sure" }));
      await user.click(button("Save answer"));
      expect(await screen.findByText(/first to vote/)).toBeVisible();
      expect(client.votes[0]).toMatchObject({
        outcome: "right",
        keep: "right",
        confidence: "sure",
        tags: { left: ["b_early"], right: [] },
      });
    });

    it("lets a misclick be changed until it is saved", async () => {
      const { user } = await study();
      await user.click(button("A is better"));
      await user.click(button("B is better"));
      expect(button("B is better")).toHaveAttribute("aria-pressed", "true");
      await user.click(button("Save answer"));
      await screen.findByText(/first to vote/);
      expect(client.votes.map((v) => v.outcome)).toEqual(["right"]);
      expect(client.votes[0]!.keep).toBeNull();
    });

    it("has room for not being able to tell", async () => {
      const { user } = await study();
      await user.click(button("Can’t tell"));
      await user.click(button("Save answer"));
      await screen.findByText(/first to vote/);
      expect(client.votes[0]!.outcome).toBe("tie");
      expect(button("Can’t tell")).toHaveAttribute("aria-pressed", "true");
    });

    it("skips without an answer, and the pair comes back last", async () => {
      const { user } = await study();
      await user.click(button("Skip for now"));
      await waitFor(() => expect(client.skipped).toEqual(["d1"]));
      expect(client.votes).toEqual([]);
      await user.click(button("A is better"));
      await user.click(button("Save answer"));
      await screen.findByText(/first to vote/);
      expect(client.votes[0]!.duel_id).toBe("d2");
      await user.click(button("Next round"));
      await user.click(button("A is better"));
      await user.click(button("Save answer"));
      await waitFor(() => expect(client.votes[1]!.duel_id).toBe("d1"));
    });

    it("marks the moment that is playing", async () => {
      const { user } = await study();
      await user.click(button("Play A"));
      await run(6);
      await user.click(button("A is better"));
      await user.click(button(/Mark this moment/));
      await user.click(button("Save answer"));
      await screen.findByText(/first to vote/);
      const { mark } = client.votes[0]!;
      expect(mark!.side).toBe("left");
      expect(mark!.ms).toBeGreaterThan(3000);
    });
  });

  it("asks older pairs nothing new", async () => {
    await enter();
    expect(screen.queryByRole("button", { name: "Can’t tell" })).toBeNull();
    expect(screen.queryByRole("button", { name: "Skip for now" })).toBeNull();
  });

  it("counts only what was still open, however many there are", async () => {
    const one = client.duels[0]!;
    client.duels = Array.from({ length: 30 }, (_, i) => ({
      ...one,
      duel_id: `d${i}`,
    }));
    client.votes = client.duels
      .slice(0, 6)
      .map((d) => ({ duel_id: d.duel_id }) as DuelVote);
    await enter();
    expect(screen.getByText("Pair 1 of 24")).toBeVisible();
    expect(screen.queryByText(/part/)).toBeNull();
  });

  it("still lists the open pairs after an answer", async () => {
    client.duels.push({ ...client.duels[0]!, duel_id: "d3" });
    const { user } = await enter();
    await user.click(button("A is better"));
    await user.click(await screen.findByRole("button", { name: "Next round" }));
    expect(screen.getByText("Show all 2 open pairs")).toBeVisible();
  });

  it("lists every open pair, and opens the one that is chosen", async () => {
    const { user } = await enter();
    await user.click(screen.getByText("Show all 2 open pairs"));
    const list = screen.getByRole("list", { name: "Open pairs" });
    const rows = within(list).getAllByRole("button");
    expect(rows).toHaveLength(2);
    expect(rows[0]).toHaveAttribute("aria-current", "true");
    await user.click(rows[1]!);
    expect(
      within(screen.getByRole("list", { name: "Open pairs" })).getAllByRole(
        "button",
      )[0],
    ).toHaveAttribute("aria-current", "true");
    expect(client.picked).toBe("d2");
  });

  it("says so when every pair is answered", async () => {
    client.duels = [];
    render(<DuelRoom client={client} listener="ann" onQueue={() => {}} />);
    expect(await screen.findByText(/No pairs are waiting/)).toBeVisible();
  });

  it("is the first thing a known listener sees", async () => {
    localStorage.setItem("rdj-review-listener", "ann");
    render(<ReviewApp client={client} />);
    expect(
      await screen.findByRole("region", { name: "Transition B" }),
    ).toBeVisible();
  });
});
