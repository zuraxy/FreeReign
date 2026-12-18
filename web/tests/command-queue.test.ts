import { describe, expect, it } from "vitest";
import { createCommandQueue } from "@/lib/music-engine/commandQueue";

const deferred = <T>() => {
  let resolve!: (value: T) => void;
  const promise = new Promise<T>((res) => {
    resolve = res;
  });
  return { promise, resolve };
};

describe("createCommandQueue (WEB-4)", () => {
  it("runs commands one at a time, in the order they were issued", async () => {
    const queue = createCommandQueue();
    const log: string[] = [];
    const first = deferred<string>();

    const a = queue.run(async () => {
      log.push("a:start");
      const value = await first.promise;
      log.push("a:end");
      return value;
    });
    const b = queue.run(async () => {
      log.push("b:start");
      return "b";
    });

    await Promise.resolve();
    await Promise.resolve();
    expect(log).toEqual(["a:start"]);
    first.resolve("a");
    await expect(a).resolves.toBe("a");
    await expect(b).resolves.toBe("b");
    expect(log).toEqual(["a:start", "a:end", "b:start"]);
  });

  it("rejects only the failing command and keeps the queue going", async () => {
    const queue = createCommandQueue();
    const failing = queue.run(async () => {
      throw new Error("network down");
    });
    const next = queue.run(async () => "still runs");

    await expect(failing).rejects.toThrow("network down");
    await expect(next).resolves.toBe("still runs");
  });

  it("reports whether a command is in flight", async () => {
    const queue = createCommandQueue();
    const gate = deferred<void>();
    expect(queue.busy()).toBe(false);
    const running = queue.run(() => gate.promise);
    expect(queue.busy()).toBe(true);
    gate.resolve();
    await running;
    expect(queue.busy()).toBe(false);
  });
});
