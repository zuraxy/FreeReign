/**
 * Builds the listening pack's page as one index.html, next to the pack's files:
 *   npm run build:pack -- --outDir <the folder that `rdj learn pack` wrote>
 * Script and styles go inside the page, so it needs no server of its own.
 */
import path from "node:path";
import react from "@vitejs/plugin-react";
import { defineConfig, type Plugin } from "vitest/config";

const oneFile = (): Plugin => ({
  name: "one-file",
  enforce: "post",
  generateBundle(_, bundle) {
    const page = bundle["index.html"];
    if (page?.type !== "asset") throw new Error("the build made no index.html");
    let html = String(page.source);
    let script = "";
    let style = "";
    for (const [name, part] of Object.entries(bundle)) {
      if (part.type === "chunk") script += part.code;
      else if (name.endsWith(".css")) style += String(part.source);
      else continue;
      delete bundle[name];
    }
    html = html
      .replace(/<script type="module"[^>]*><\/script>/, "")
      .replace(/<link rel="stylesheet"[^>]*>/, "")
      .replace("</head>", () => `<style>${style}</style></head>`)
      .replace(
        "</body>",
        () =>
          `<script type="module">${script.replace(/<\/script/g, "<\\/script")}</script></body>`,
      );
    page.source = html;
  },
});

export default defineConfig({
  root: __dirname,
  base: "./",
  plugins: [react(), oneFile()],
  resolve: { alias: { "@": path.resolve(__dirname, "..") } },
  build: {
    emptyOutDir: false, // the pack's files are there already
    modulePreload: false,
    assetsInlineLimit: Number.MAX_SAFE_INTEGER,
  },
});
