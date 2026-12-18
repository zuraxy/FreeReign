import { cleanup, render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { PackApp } from "@/components/review/PackApp";
import {
  PackReviewClient,
  type Pack,
  type PackNote,
  type PackVote,
  type SharedAnswers,
} from "@/lib/review/PackReviewClient";
import { connectShared } from "@/lib/review/shared";
import type { DuelVote } from "@/lib/review/types";
import { FakeReviewClient } from "@/tests/review-fake";

const pack: Pack = {
  schema: 1,
  pack: "0123456789abcdef",
  listener: "zed",
  duels: new FakeReviewClient().duels,
  covers: {},
};
const technique = {
  picks: 0,
  technique: "Echo out",
  bars: 4,
  seconds: 8,
  leaves_s: 1,
  enters_s: 2,
};
const found = (duelId: string) => ({
  duel_id: duelId,
  listeners: 1,
  tie: 0,
  both_bad: 0,
  both_good: 0,
  left: { ...technique, picks: 1 },
  right: technique,
});
const readResult = vi.fn(async (id: string) => found(id));
const vote = (duelId: string, outcome: DuelVote["outcome"] = "right") => ({
  vote_id: `vote-${duelId}`,
  reviewer: "zed",
  duel_id: duelId,
  outcome,
  played: { left: [[0, 30000]], right: [[0, 30000]] } as DuelVote["played"],
  first_play: "left" as const,
});
const make = (storage: Storage | null = localStorage) =>
  new PackReviewClient(pack, readResult, storage);

beforeEach(() => {
  localStorage.clear();
  readResult.mockClear();
});
afterEach(() => {
  cleanup();
  vi.restoreAllMocks();
  delete (window as { claude?: unknown }).claude;
});

describe("the start of a pack", () => {
  it("says how many pairs are still open, not how many there were", async () => {
    await make().vote(vote("d1"));
    render(<PackApp load={async () => pack} readResult={readResult} />);
    expect(await screen.findByText(/1 pair to go/)).toBeVisible();
  });
});

describe("PackReviewClient", () => {
  it("reads what the versions did only after the answer", async () => {
    const client = make();
    const first = await client.nextDuel();
    expect(first).toMatchObject({ total: 2, answered: 0, result: null });
    expect(readResult).not.toHaveBeenCalled();
    const got = await client.vote(vote("d1"));
    expect(got).toMatchObject({ answered: 1, today: 1 });
    expect(got.duel?.duel_id).toBe("d2");
    // The listener's own answer joins the ones the pack came with
    expect(got.result).toMatchObject({ outcome: "right", listeners: 2 });
    expect(got.result!.left.picks).toBe(1);
    expect(got.result!.right.picks).toBe(1);
  });

  it("keeps answers across a refresh, and the first one counts", async () => {
    await make().vote(vote("d1"));
    const again = make();
    expect((await again.nextDuel()).duel?.duel_id).toBe("d2");
    await again.vote(vote("d1", "left"));
    expect(again.answers().votes.map((v) => v.outcome)).toEqual(["right"]);
  });

  it("moves on when the result can't be read", async () => {
    readResult.mockRejectedValueOnce(new Error("gone"));
    const got = await make().vote(vote("d1"));
    expect(got.result).toBeNull();
    expect(got.answered).toBe(1);
  });

  it("gives the answers in the form the laptop takes", async () => {
    const client = make();
    await client.vote(vote("d1"));
    const sent = client.answers();
    expect(sent).toMatchObject({ pack: pack.pack, listener: "zed" });
    expect(sent.votes[0]).toMatchObject({
      vote_id: "vote-d1",
      duel_id: "d1",
      first_play: "left",
    });
    expect(sent.votes[0]!.answered).toMatch(/^\d{4}-\d\d-\d\dT[\d:.]{5,15}Z$/);
    expect(sent.votes[0]).not.toHaveProperty("reviewer");
  });

  it("sends what is waiting, and takes answers from another device", async () => {
    const kept: PackVote[] = [];
    const client = make();
    await client.vote(vote("d1"));
    expect(client.unsent).toBe(1);
    const other = { ...client.answers().votes[0]!, duel_id: "d2" };
    const shared: SharedAnswers = {
      load: async () => ({ votes: [other], notes: [] }),
      save: async (v) => void kept.push(v),
      saveNote: async () => undefined,
    };
    expect(await client.connect(shared)).toBe(true);
    expect(kept.map((v) => v.duel_id)).toEqual(["d1"]);
    expect(client.unsent).toBe(0);
    expect((await client.nextDuel()).answered).toBe(2);
  });

  it("says so when an answer didn't get through, and keeps it", async () => {
    const client = make();
    await client.connect({
      load: async () => ({ votes: [], notes: [] }),
      save: async () => Promise.reject(new Error("no")),
      saveNote: async () => undefined,
    });
    await client.vote(vote("d1"));
    await waitFor(() => expect(client.unsent).toBe(1));
    expect(client.answers().votes).toHaveLength(1);
  });

  it("keeps notes with the answers, and the latest text wins", async () => {
    const client = make();
    await client.note("zed", "d1", { left: "early", right: "", both: "" });
    await client.note("zed", "d1", { left: "late", right: "", both: "" });
    const again = make();
    expect((await again.nextDuel()).notes?.left).toBe("late");
    const [note, ...rest] = again.answers().notes;
    expect(rest).toEqual([]);
    expect(note).toMatchObject({ duel_id: "d1", notes: { left: "late" } });
    expect(note!.written).toMatch(/^\d{4}-\d\d-\d\dT[\d:.]{5,15}Z$/);
    const kept: PackNote[] = [];
    const newer = {
      duel_id: "d2",
      notes: { left: "", right: "", both: "from the phone" },
      written: "2030-01-01T00:00:00.000Z",
    };
    const shared: SharedAnswers = {
      load: async () => ({ votes: [], notes: [newer] }),
      save: async () => undefined,
      saveNote: async (n) => void kept.push(n),
    };
    expect(again.unsent).toBe(1);
    expect(await again.connect(shared)).toBe(true);
    expect(kept.map((n) => n.duel_id)).toEqual(["d1"]);
    expect(again.unsent).toBe(0);
    expect(again.answers().notes).toHaveLength(2);
  });

  it("keeps the study's extra answers, and names the pack's version", async () => {
    const client = new PackReviewClient(
      { ...pack, manifest: "abc" },
      readResult,
      localStorage,
    );
    const more = {
      keep: "both" as const,
      confidence: "unsure" as const,
      tags: { left: ["bass" as const], right: [] },
      mark: { side: "left" as const, ms: 900 },
    };
    await client.vote({ ...vote("d1", "tie"), ...more });
    const sent = client.answers();
    expect(sent.manifest).toBe("abc");
    expect(sent.votes[0]).toMatchObject({ outcome: "tie", ...more });
    expect(make().answers()).not.toHaveProperty("manifest");
  });

  it("brings a skipped pair back at the end, also after a refresh", async () => {
    const got = await make().skip("zed", "d1");
    expect(got.duel?.duel_id).toBe("d2");
    expect(got.answered).toBe(0);
    const again = make();
    expect((await again.nextDuel()).duel?.duel_id).toBe("d2");
    expect((await again.vote(vote("d2"))).duel?.duel_id).toBe("d1");
  });

  it("lists what is open, and can start with any of it", async () => {
    const client = make();
    expect((await client.nextDuel()).left?.map((x) => x.duel_id)).toEqual([
      "d1",
      "d2",
    ]);
    const got = await client.pick("zed", "d2");
    expect(got.duel?.duel_id).toBe("d2");
    expect((await client.vote(vote("d2"))).left).toHaveLength(1);
  });

  it("picks up answers from this listener's earlier packs only", async () => {
    const at = { answered: "2026-12-16T10:00:00.000Z" };
    const keep = (id: string, votes: unknown[]) =>
      localStorage.setItem(`rdj-pack:${id}`, JSON.stringify(votes));
    keep("mine", [
      { ...vote("d1"), ...at },
      { ...vote("gone"), ...at },
    ]);
    keep("someone", [{ ...vote("d2"), ...at }]);
    const later = { ...pack, pack: "new", earlier: ["mine"] };
    const client = new PackReviewClient(later, readResult, localStorage);
    expect(client.answers().votes.map((v) => v.duel_id)).toEqual(["d1"]);
    const got = await client.nextDuel();
    expect(got.duel?.duel_id).toBe("d2");
    expect(localStorage.getItem("rdj-pack:new")).toContain("d1");
  });

  it("still reads answers kept before there were notes", async () => {
    const old = [{ ...vote("d1"), answered: "2026-12-16T10:00:00.000Z" }];
    localStorage.setItem(`rdj-pack:${pack.pack}`, JSON.stringify(old));
    expect(make().answers()).toMatchObject({ votes: old, notes: [] });
  });
});

describe("connectShared", () => {
  const use = (parts: Record<string, unknown>) => {
    (window as { claude?: unknown }).claude = {
      use: async (name: string) => parts[name] ?? null,
    };
  };

  it("is off where the page can't save for this viewer", async () => {
    expect(await connectShared(pack)).toBeNull();
    use({ user: { id: async () => "u1", can: async () => false }, db: {} });
    expect(await connectShared(pack)).toBeNull();
    use({ user: { id: async () => null, can: async () => null }, db: {} });
    expect(await connectShared(pack)).toBeNull();
  });

  it("keeps each answer in the viewer's own place", async () => {
    const docs = new Map<string, Record<string, unknown>>();
    use({
      user: { id: async () => "u1", can: async () => null },
      db: {
        doc: (path: string) => ({
          set: async (data: Record<string, unknown>) =>
            void docs.set(path, data),
        }),
        collection: (path: string) => ({
          get: async () => ({
            docs: [...docs]
              .filter(([key]) => key.startsWith(`${path}/`))
              .map(([, data]) => ({ data: () => data })),
          }),
        }),
      },
    });
    const shared = (await connectShared(pack))!;
    const client = make();
    await client.vote(vote("d1"));
    await client.connect(shared);
    expect([...docs.keys()]).toEqual(["answers/u1", "answers/u1/votes/d1"]);
    docs.set("answers/u1/votes/old", { pack: "another", duel_id: "d2" });
    await client.note("zed", "d2", { left: "", right: "", both: "hm" });
    await waitFor(() => expect(docs.has("answers/u1/notes/d2")).toBe(true));
    const there = await shared.load();
    expect(there.votes.map((v) => v.duel_id)).toEqual(["d1"]);
    expect(there.notes.map((n) => n.notes.both)).toEqual(["hm"]);
  });
});

describe("PackApp", () => {
  const load = async () => pack;
  const start = (name: string | RegExp) =>
    screen.findByRole("button", { name });

  it("asks who is listening before it shows a duel", async () => {
    render(<PackApp load={load} readResult={readResult} />);
    const user = userEvent.setup();
    await user.click(await start("I’m zed, start"));
    expect(
      await screen.findByRole("region", { name: "Transition A" }),
    ).toBeVisible();
    expect(screen.queryByText(/not saved/i)).toBeNull();
  });

  it("keeps nothing for someone who is only looking", async () => {
    render(<PackApp load={load} readResult={readResult} />);
    const user = userEvent.setup();
    await user.click(await start("Just looking"));
    expect(await screen.findByText(/answers aren’t kept/i)).toBeVisible();
    expect(screen.queryByRole("button", { name: /copy/i })).toBeNull();
    expect(
      Object.keys(localStorage).some((key) => key.startsWith("rdj-pack")),
    ).toBe(false);
  });

  it("gives the answers as text to send back", async () => {
    await make().vote(vote("d1"));
    render(<PackApp load={load} readResult={readResult} />);
    const user = userEvent.setup();
    const write = vi.spyOn(navigator.clipboard, "writeText");
    await user.click(await start("I’m zed, start"));
    await user.click(await start("Copy my answers (1)"));
    expect(JSON.parse(write.mock.calls[0]![0]).votes).toHaveLength(1);
    expect(await screen.findByText(/copied/i)).toBeVisible();
  });

  it("shows the text itself where copying isn't allowed", async () => {
    await make().vote(vote("d1"));
    render(<PackApp load={load} readResult={readResult} />);
    const user = userEvent.setup();
    vi.spyOn(navigator.clipboard, "writeText").mockRejectedValue(
      new Error("no"),
    );
    await user.click(await start("I’m zed, start"));
    await user.click(await start("Copy my answers (1)"));
    const box = await screen.findByRole("textbox", { name: "Your answers" });
    expect(JSON.parse((box as HTMLTextAreaElement).value).pack).toBe(pack.pack);
  });

  it("ends with sending the answers, not with engine commands", async () => {
    const done = make();
    await done.vote(vote("d1"));
    await done.vote(vote("d2"));
    render(<PackApp load={load} readResult={readResult} />);
    await userEvent.setup().click(await start("I’m zed, start"));
    expect(await screen.findByText("Everything is answered")).toBeVisible();
    expect(screen.queryByText(/rdj/)).toBeNull();
  });

  it("says when the listening set can't be loaded", async () => {
    render(
      <PackApp
        load={async () => Promise.reject(new Error("x"))}
        readResult={readResult}
      />,
    );
    expect(await screen.findByRole("alert")).toHaveTextContent(/reload/i);
  });
});
