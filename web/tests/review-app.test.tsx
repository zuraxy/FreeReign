import {
  act,
  cleanup,
  render,
  screen,
  waitFor,
  within,
} from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { ReviewApp } from "@/components/review/ReviewApp";
import { blankSession, FakeReviewClient } from "@/tests/review-fake";

let client: FakeReviewClient;
const playing = new Set<HTMLMediaElement>();

beforeEach(() => {
  localStorage.clear();
  sessionStorage.clear();
  playing.clear();
  client = new FakeReviewClient();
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
  vi.restoreAllMocks();
});

async function enter() {
  const user = userEvent.setup();
  const view = render(<ReviewApp client={client} />);
  await user.type(await screen.findByLabelText("Who is listening?"), "ann");
  await user.click(screen.getByRole("button", { name: "Start listening" }));
  await user.click(screen.getByRole("button", { name: "Library" }));
  const [first] = await screen.findAllByRole("button", { name: /First Song/ });
  await user.click(first!);
  await screen.findByRole("region", { name: "Version A" });
  return { user, view };
}
const mark = (label: string, name: string) =>
  screen.getByRole("button", { name: `${label}, Version ${name}` });

describe("ReviewApp", () => {
  it("asks who is listening before anything can be opened", async () => {
    render(<ReviewApp client={client} />);
    expect(await screen.findByLabelText("Who is listening?")).toBeVisible();
    expect(screen.queryByRole("region", { name: "Transition A" })).toBeNull();
    await userEvent.click(screen.getByRole("button", { name: "Library" }));
    const rows = await screen.findAllByRole("button", { name: /First Song/ });
    expect(rows.every((row) => (row as HTMLButtonElement).disabled)).toBe(true);
    expect(screen.getByText(/Too few versions/)).toBeInTheDocument();
  });

  it("shows what is still open, with finished comparisons folded away", async () => {
    const { comparisons } = await client.comparisons();
    const [row] = comparisons;
    vi.spyOn(client, "comparisons").mockResolvedValue({
      can_render: true,
      comparisons: [
        row!,
        { ...row!, comparison_id: "done", status: "completed" },
      ],
    });
    render(<ReviewApp client={client} />);
    await userEvent.click(
      await screen.findByRole("button", { name: "Library" }),
    );
    await userEvent.click(await screen.findByText("Show 1 finished"));
    const [open, done] = screen.getAllByRole("button", { name: /First Song/ });
    expect(open).toHaveTextContent("Not started");
    expect(open!.closest("details")).toBeNull();
    expect(done).toHaveTextContent("Finished");
    expect(done!.closest("details")).not.toBeNull();
  });

  it("keeps the three marks independent on every version", async () => {
    const { user } = await enter();
    for (const name of ["A", "B", "C"]) {
      await user.click(mark("Best of three", name));
    }
    await user.click(mark("Bad", "A"));
    await user.click(mark("Good", "A"));
    for (const label of ["Bad", "Good", "Best of three"]) {
      expect(mark(label, "A")).toHaveAttribute("aria-pressed", "true");
    }
    expect(mark("Best of three", "C")).toHaveAttribute("aria-pressed", "true");
    expect(mark("Bad", "C")).toHaveAttribute("aria-pressed", "false");
    await waitFor(() => expect(client.current.revision).toBe(5));
    expect(screen.getByText("Saved")).toBeInTheDocument();
  });

  it("plays one version at a time and never by itself", async () => {
    const { user } = await enter();
    expect(playing.size).toBe(0);
    await user.click(screen.getByRole("button", { name: "Play Version A" }));
    await user.click(screen.getByRole("button", { name: "Play Version C" }));
    expect([...playing].map((x) => x.getAttribute("src"))).toEqual([
      "/media/s1-C",
    ]);
    await user.keyboard("2");
    expect([...playing].map((x) => x.getAttribute("src"))).toEqual([
      "/media/s1-B",
    ]);
    await user.click(screen.getByRole("button", { name: "Pause" }));
    expect(playing.size).toBe(0);
  });

  it("marks the version that is playing from the keyboard, but not while typing", async () => {
    const { user } = await enter();
    await user.keyboard("1xb");
    expect(mark("Bad", "A")).toHaveAttribute("aria-pressed", "true");
    expect(mark("Best of three", "A")).toHaveAttribute("aria-pressed", "true");
    await user.type(
      screen.getByLabelText("Anything else about this comparison"),
      "xgb 123",
    );
    expect(mark("Bad", "A")).toHaveAttribute("aria-pressed", "true");
    expect(mark("Good", "A")).toHaveAttribute("aria-pressed", "false");
    await user.tab();
    await waitFor(() => expect(client.current.state.note).toBe("xgb 123"));
  });

  it("shows what each version was only after finishing, when asked", async () => {
    const { user } = await enter();
    expect(screen.queryByText(/rule-/)).toBeNull();
    expect(
      screen.queryByRole("button", { name: "Show which is which" }),
    ).toBeNull();
    await user.click(screen.getByRole("button", { name: "Finish review" }));
    expect(screen.queryByText(/rule-/)).toBeNull();
    await user.click(
      await screen.findByRole("button", { name: "Show which is which" }),
    );
    expect(await screen.findByText("rule-3")).toBeInTheDocument();
  });

  it("comes back to the open review after a refresh, without playing", async () => {
    const { user, view } = await enter();
    await user.click(mark("Good", "B"));
    await user.click(screen.getByRole("button", { name: /Mark this moment/ }));
    await waitFor(() => expect(client.current.state.bookmarks).toHaveLength(1));
    view.unmount();
    render(<ReviewApp client={client} />);
    await screen.findByRole("region", { name: "Version B" });
    expect(mark("Good", "B")).toHaveAttribute("aria-pressed", "true");
    expect(screen.getByText("Marked moments")).toBeInTheDocument();
    expect(playing.size).toBe(0);
  });

  it("says when changes aren't saved yet", async () => {
    const { user } = await enter();
    client.offline = true;
    await user.click(mark("Good", "A"));
    expect(await screen.findByText(/Not saved yet/)).toBeInTheDocument();
    client.offline = false;
    await user.click(screen.getByRole("button", { name: "Try now" }));
    expect(await screen.findByText("Saved")).toBeInTheDocument();
  });

  it("keeps a missing version visible", async () => {
    client = new FakeReviewClient(blankSession("s1", ["B"]));
    await enter();
    expect(screen.getByText(/This version couldn’t be made/)).toBeVisible();
    expect(screen.queryByRole("button", { name: "Play Version B" })).toBeNull();
  });

  it("says when a version's audio can't be played", async () => {
    const made: HTMLAudioElement[] = [];
    const Real = window.Audio;
    vi.stubGlobal(
      "Audio",
      class {
        constructor() {
          const audio = new Real();
          made.push(audio);
          return audio;
        }
      },
    );
    await enter();
    act(() => void made.at(-3)!.dispatchEvent(new Event("error")));
    const card = screen.getByRole("region", { name: "Version A" });
    expect(within(card).getByText(/can’t be played/)).toBeInTheDocument();
    vi.unstubAllGlobals();
  });

  it("makes three versions of another pair", async () => {
    const { user } = await enter();
    await user.click(screen.getByRole("button", { name: "All comparisons" }));
    await user.type(await screen.findByLabelText("Song playing now"), "alpha");
    await user.click(await screen.findByRole("button", { name: /Alpha/ }));
    await user.type(screen.getByLabelText("Song that comes next"), "beta");
    await user.click(await screen.findByRole("button", { name: /Beta/ }));
    await user.click(
      screen.getByRole("button", { name: "Make three versions" }),
    );
    await user.click(
      await screen.findByRole("button", { name: "Listen to it" }),
    );
    expect(
      await screen.findByRole("region", { name: "Version A" }),
    ).toBeVisible();
  });

  it("shows counts and writes an export", async () => {
    const user = userEvent.setup();
    render(<ReviewApp client={client} />);
    await user.click(await screen.findByRole("button", { name: "You" }));
    await user.click(
      await screen.findByRole("button", { name: "Results and export" }),
    );
    expect(await screen.findByText(/1 of 2 reviews count/)).toBeInTheDocument();
    expect(screen.getByText(/not all three heard \(1\)/)).toBeInTheDocument();
    await user.click(screen.getByRole("button", { name: "Export reviews" }));
    expect(await screen.findByText("/lab/exports/e1")).toBeInTheDocument();
  });
});
