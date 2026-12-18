import { afterEach, describe, expect, it, vi } from "vitest";
import { readPackFile } from "@/lib/review/packFiles";

afterEach(() => {
  vi.unstubAllGlobals();
  globalThis.rdjFiles = undefined;
});

/** What a browser does with the script the page adds: run it, or say it isn't there. */
function whenAdded(run: (script: HTMLScriptElement) => void) {
  const seen = new MutationObserver((changes) => {
    for (const node of changes.flatMap((c) => [...c.addedNodes]))
      if (node instanceof HTMLScriptElement) run(node);
  });
  seen.observe(document.head, { childList: true });
  return seen;
}

describe("a pack's files", () => {
  it("come from their script copies when the page is opened from disk", async () => {
    const fetched = vi.fn();
    vi.stubGlobal("fetch", fetched);
    const seen = whenAdded((script) => {
      expect(script.getAttribute("src")).toBe("pack.json.js");
      globalThis.rdjFiles = { "pack.json": { pack: "p1" } };
      script.onload?.(new Event("load"));
    });
    expect(await readPackFile("pack.json", true)).toEqual({ pack: "p1" });
    expect(fetched).not.toHaveBeenCalled();
    seen.disconnect();
  });

  it("say so when one is missing", async () => {
    const seen = whenAdded((script) => script.onerror?.(new Event("error")));
    await expect(readPackFile("results/x.json", true)).rejects.toThrow(
      "not in this folder",
    );
    seen.disconnect();
  });

  it("are fetched from a server", async () => {
    vi.stubGlobal(
      "fetch",
      vi.fn(async () => ({ ok: true, json: async () => ({ pack: "p2" }) })),
    );
    expect(await readPackFile("pack.json", false)).toEqual({ pack: "p2" });
  });
});
