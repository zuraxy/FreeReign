import { beforeEach, describe, expect, it, vi } from "vitest";
import { ListeningTracker, type Stretch } from "@/lib/review/listening";
import { Outbox, sendLeftovers, type OutboxView } from "@/lib/review/outbox";
import { applyAction, fromEvent, project } from "@/lib/review/state";
import { blankSession, FakeReviewClient } from "@/tests/review-fake";

const flush = async () => {
  for (let i = 0; i < 12; i += 1) await Promise.resolve();
};

describe("marks", () => {
  it("accepts all eight combinations and never clears another mark", () => {
    for (let bits = 0; bits < 8; bits += 1) {
      const marks = {
        bad: Boolean(bits & 1),
        good: Boolean(bits & 2),
        best: Boolean(bits & 4),
      };
      let session = blankSession();
      for (const [mark, on] of Object.entries(marks)) {
        session = applyAction(session, {
          type: "marks_changed",
          arm: "s1-A",
          marks: { [mark]: on },
        });
      }
      expect(session.state.arms["s1-A"]!.marks).toEqual(marks);
    }
  });

  it("allows a heart on every version", () => {
    const session = project(
      blankSession(),
      ["A", "B", "C"].map((name) => ({
        type: "marks_changed" as const,
        arm: `s1-${name}`,
        marks: { best: true },
      })),
    );
    const arms = Object.values(session.state.arms);
    expect(arms.every((arm) => arm.marks.best)).toBe(true);
  });
});

describe("times around the handover", () => {
  it("reads as seconds before and after", () => {
    expect(fromEvent(17500, 20000)).toBe("−2.5 s");
    expect(fromEvent(20000, 20000)).toBe("0.0 s");
    expect(fromEvent(21000, 20000)).toBe("+1.0 s");
  });
});

describe("ListeningTracker", () => {
  let got: Stretch[];
  let tracker: ListeningTracker;
  beforeEach(() => {
    got = [];
    tracker = new ListeningTracker((stretch) => got.push(stretch));
  });
  const play = (from: number, to: number, clock = 0, arm = "a") => {
    for (let t = 0; t <= to - from; t += 250) {
      tracker.tick({ arm, at_ms: from + t, now_ms: clock + t, audible: true });
    }
  };

  it("reports a continuous stretch once playback stops", () => {
    play(1000, 4000);
    tracker.flush();
    expect(got).toEqual([
      { arm: "a", start_ms: 1000, end_ms: 4000, wall_ms: 3000, starts: true },
    ]);
  });

  it("reports long playback in parts that join up and counts one play", () => {
    play(0, 12000);
    tracker.flush();
    expect(got.map((s) => [s.start_ms, s.end_ms, s.starts])).toEqual([
      [0, 5000, true],
      [5000, 10000, false],
      [10000, 12000, false],
    ]);
  });

  it("does not count a seek, a stall or silence as listening", () => {
    play(0, 2000);
    tracker.tick({ arm: "a", at_ms: 39000, now_ms: 2250, audible: true });
    tracker.tick({ arm: "a", at_ms: 39000, now_ms: 9000, audible: true });
    tracker.tick({ arm: "a", at_ms: 39500, now_ms: 9500, audible: false });
    tracker.flush();
    expect(got.map((s) => [s.start_ms, s.end_ms])).toEqual([[0, 2000]]);
  });

  it("keeps versions apart and counts a replay", () => {
    play(0, 1000);
    tracker.pressedPlay();
    play(0, 1000, 5000, "b");
    tracker.pressedPlay();
    play(0, 1000, 9000, "a");
    tracker.flush();
    expect(got.map((s) => [s.arm, s.starts])).toEqual([
      ["a", true],
      ["b", true],
      ["a", true],
    ]);
  });
});

describe("Outbox", () => {
  let client: FakeReviewClient;
  let views: OutboxView[];
  const open = () =>
    new Outbox(client, client.current, (v) => views.push(v), localStorage);
  const mark = (outbox: Outbox, name: string, on = true) =>
    outbox.add({ type: "marks_changed", arm: "s1-A", marks: { [name]: on } });

  beforeEach(() => {
    vi.useFakeTimers();
    localStorage.clear();
    client = new FakeReviewClient();
    views = [];
  });

  it("shows a change at once and then as saved", async () => {
    const outbox = open();
    mark(outbox, "good");
    expect(outbox.view.save).toBe("saving");
    expect(outbox.view.session.state.arms["s1-A"]!.marks.good).toBe(true);
    mark(outbox, "best");
    await flush();
    expect(outbox.view.save).toBe("saved");
    expect(client.current.revision).toBe(2);
    expect(localStorage.length).toBe(0);
  });

  it("keeps trying while the engine is away", async () => {
    const outbox = open();
    client.offline = true;
    mark(outbox, "good");
    await flush();
    expect(outbox.view.save).toBe("retrying");
    client.offline = false;
    await vi.advanceTimersByTimeAsync(1000);
    expect(outbox.view.save).toBe("saved");
    expect(client.sent).toHaveLength(1);
  });

  it("does not lose a change to a refresh in the middle of saving", async () => {
    const before = open();
    client.offline = true;
    mark(before, "good");
    mark(before, "best");
    await flush();
    before.close();
    client.offline = false;
    const after = open();
    expect(after.view.session.state.arms["s1-A"]!.marks.best).toBe(true);
    await flush();
    expect(client.current.state.arms["s1-A"]!.marks).toEqual({
      bad: false,
      good: true,
      best: true,
    });
  });

  it("does not save twice when only the reply was lost", async () => {
    const outbox = open();
    client.loseReply = true;
    mark(outbox, "good");
    await flush();
    await vi.advanceTimersByTimeAsync(1000);
    expect(outbox.view.save).toBe("saved");
    expect(client.current.revision).toBe(1);
  });

  it("shows the latest state after a change in another window", async () => {
    const outbox = open();
    client.change({ type: "pair_fit_changed", fit: "no" });
    mark(outbox, "good");
    await flush();
    expect(outbox.view.session.state.pair_fit).toBe("no");
    expect(outbox.view.session.state.arms["s1-A"]!.marks.good).toBe(false);
    expect(outbox.view.notice).toMatch(/another window/);
    mark(outbox, "good");
    await flush();
    expect(client.current.state.arms["s1-A"]!.marks.good).toBe(true);
  });

  it("finishes sending after the page has moved on", async () => {
    const outbox = open();
    mark(outbox, "good");
    mark(outbox, "best");
    outbox.add({ type: "skip" });
    outbox.close();
    await flush();
    expect(client.current.state.status).toBe("skipped");
    expect(localStorage.length).toBe(0);
  });

  it("sends what an earlier visit left behind", async () => {
    const outbox = open();
    client.offline = true;
    mark(outbox, "bad");
    await flush();
    outbox.close();
    await sendLeftovers(client, localStorage);
    expect(localStorage.length).toBe(1);
    client.offline = false;
    await sendLeftovers(client, localStorage);
    await flush();
    expect(client.current.state.arms["s1-A"]!.marks.bad).toBe(true);
    expect(localStorage.length).toBe(0);
  });

  it("drops a refused change and says why", async () => {
    const outbox = open();
    client.refuse = "this review is already submitted";
    mark(outbox, "good");
    await flush();
    expect(outbox.view.save).toBe("saved");
    expect(outbox.view.notice).toMatch(/already submitted/);
  });
});
