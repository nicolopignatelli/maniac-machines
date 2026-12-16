// SPDX-License-Identifier: GPL-3.0-or-later
// The app in a real browser, for the tests of how it is drawn
// (tests/browser/): the vendored headless Chrome (tools/test gives its path
// as BROWSER), driven over the DevTools protocol with Node's own WebSocket,
// on the app's pages served as the Studio serves them, by a stand-in for the
// server that sends a project down its live updates and nothing else.

import { spawn } from "node:child_process";
import { mkdtempSync, readFileSync, rmSync, existsSync } from "node:fs";
import { createServer } from "node:http";
import { tmpdir } from "node:os";
import { extname, join, normalize } from "node:path";

const SRC = new URL("../../src/", import.meta.url).pathname;
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".mjs": "text/javascript", ".css": "text/css",
  ".svg": "image/svg+xml", ".png": "image/png" };

// Serves app/src, and `projects` ({id: the server's JSON for it}) down the
// live updates: a project's whole state as its first event, as the server
// sends it (server/docs/studio.md). Resolves to its address.
function serve(projects) {
  const server = createServer((request, response) => {
    const path = decodeURIComponent(new URL(request.url, "http://x").pathname);
    const live = path.match(/^\/api\/events\/projects\/([^/]+)$/);
    if (live) {
      const project = projects[live[1]];
      if (!project) return response.writeHead(404).end();
      response.writeHead(200, { "content-type": "text/event-stream", "cache-control": "no-store" });
      response.write(`event: project\ndata: ${JSON.stringify(project)}\n\n`);
      return;   // kept open, as the server keeps it
    }
    if (path === "/api/events/projects") {
      response.writeHead(200, { "content-type": "text/event-stream" });
      response.write(`event: projects\ndata: ${JSON.stringify({ projects: Object.values(projects).map((p) => p.project) })}\n\n`);
      return;
    }
    const file = normalize(join(SRC, path === "/" ? "index.html" : path));
    if (!file.startsWith(SRC) || !existsSync(file)) return response.writeHead(404).end();
    response.writeHead(200, { "content-type": TYPES[extname(file)] ?? "application/octet-stream" });
    response.end(readFileSync(file));
  });
  return new Promise((resolve) => server.listen(0, "127.0.0.1", () =>
    resolve({ url: `http://127.0.0.1:${server.address().port}`, close: () => server.closeAllConnections() || server.close() })));
}

// The browser, started on its own profile; its DevTools address is what it
// prints when it listens.
function launch() {
  const program = process.env.BROWSER;
  if (!program) throw new Error("BROWSER isn't set: run the tests with tools/test");
  const profile = mkdtempSync(join(tmpdir(), "maniac-app-tests-"));
  const args = ["--remote-debugging-port=0", `--user-data-dir=${profile}`, "--no-first-run", "--hide-scrollbars",
    "--font-render-hinting=none", ...(process.platform === "linux" ? ["--no-sandbox"] : []), "about:blank"];
  const child = spawn(program, args, { stdio: ["ignore", "ignore", "pipe"] });
  return new Promise((resolve, reject) => {
    let said = "";
    child.stderr.on("data", (chunk) => {
      said += chunk;
      const found = said.match(/DevTools listening on (ws:\/\/\S+)/);
      if (found) resolve({ child, address: found[1], profile });
    });
    child.on("exit", (code) => reject(new Error(`the browser stopped (${code}) before listening:\n${said}`)));
  });
}

// One connection to the browser: send(method, params, session) resolves to
// the result, or rejects with the protocol's error.
async function connect(address) {
  const socket = new WebSocket(address);
  await new Promise((resolve, reject) => {
    socket.addEventListener("open", resolve, { once: true });
    socket.addEventListener("error", reject, { once: true });
  });
  let next = 0;
  const waiting = new Map();
  socket.addEventListener("message", ({ data }) => {
    const message = JSON.parse(data);
    const pending = waiting.get(message.id);
    if (!pending) return;
    waiting.delete(message.id);
    if (message.error) pending.reject(new Error(`${message.error.message} (${message.error.code})`));
    else pending.resolve(message.result);
  });
  return {
    send(method, params = {}, sessionId = undefined) {
      const id = ++next;
      socket.send(JSON.stringify({ id, method, params, ...(sessionId ? { sessionId } : {}) }));
      return new Promise((resolve, reject) => waiting.set(id, { resolve, reject }));
    },
    close: () => socket.close(),
  };
}

// A browser for a test file: open(path, {width, height}) gives a page at the
// app's `path` (an address such as #/projects/ID/rooms), once `ready`
// (a selector) is on it; close() ends it all.
export async function browser(projects) {
  const server = await serve(projects);
  const { child, address, profile } = await launch();
  const cdp = await connect(address);
  return {
    async open(path, { width = 1400, height = 900, ready = ".workspace > *" } = {}) {
      const { targetId } = await cdp.send("Target.createTarget", { url: "about:blank" });
      const { sessionId } = await cdp.send("Target.attachToTarget", { targetId, flatten: true });
      await cdp.send("Emulation.setDeviceMetricsOverride", { width, height, deviceScaleFactor: 1, mobile: false },
        sessionId);
      await cdp.send("Page.navigate", { url: `${server.url}/${path}` }, sessionId);
      const page = {
        // The value of `expression` (a JavaScript expression) in the page, awaited.
        async evaluate(expression) {
          const { result, exceptionDetails } = await cdp.send("Runtime.evaluate",
            { expression, returnByValue: true, awaitPromise: true }, sessionId);
          if (exceptionDetails) throw new Error(exceptionDetails.exception?.description ?? exceptionDetails.text);
          return result.value;
        },
        // Each element's box on the screen, for `selector`: [{left, right, top, bottom, width, height}].
        boxes(selector) {
          return page.evaluate(`[...document.querySelectorAll(${JSON.stringify(selector)})].map((e) => {
            const r = e.getBoundingClientRect();
            return { left: r.left, right: r.right, top: r.top, bottom: r.bottom, width: r.width, height: r.height };
          })`);
        },
        close: () => cdp.send("Target.closeTarget", { targetId }),
      };
      for (let tries = 0; !(await page.evaluate(`!!document.querySelector(${JSON.stringify(ready)})`)); tries++) {
        if (tries > 200) throw new Error(`${path}: nothing matched ${ready}`);
        await new Promise((resolve) => setTimeout(resolve, 25));
      }
      await page.evaluate("document.fonts.ready.then(() => true)");
      return page;
    },
    async close() {
      cdp.close();
      child.kill();
      await new Promise((resolve) => child.once("exit", resolve));
      server.close();
      rmSync(profile, { recursive: true, force: true });
    },
  };
}
