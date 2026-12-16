// SPDX-License-Identifier: GPL-3.0-or-later
// The page as the tests see it, loaded before every test file (tools/test):
// the app's index.html in linkedom's DOM, with what the app takes from the
// browser that linkedom lacks standing in for it: the address (whose hash,
// set, fires "hashchange" as a browser does, a moment later), the storage,
// the server's live updates (a stream a test drives), CSS.escape and
// scrolling.

import { readFileSync } from "node:fs";
import { parseHTML } from "../../toolchain/linkedom.mjs";

const html = readFileSync(new URL("../../src/index.html", import.meta.url), "utf8");
const { window, document, Event, HTMLElement } = parseHTML(html);

function define(name, value) {
  Object.defineProperty(globalThis, name, { value, configurable: true, writable: true });
}

let hash = "";
const location = {
  get hash() {
    return hash;
  },
  set hash(value) {
    const next = value && !String(value).startsWith("#") ? `#${value}` : String(value);
    if (next === hash) return;
    hash = next;
    setTimeout(() => window.dispatchEvent(new Event("hashchange")));
  },
};

const stored = new Map();
const localStorage = {
  getItem: (key) => (stored.has(key) ? stored.get(key) : null),
  setItem: (key, value) => stored.set(key, String(value)),
  removeItem: (key) => stored.delete(key),
  clear: () => stored.clear(),
};

// The server's live updates (server/docs/studio.md), one stream per scope
// the page follows, which a test drives: emit(name, data) sends an event,
// refuse() turns the scope down.
export const streams = [];

class EventSource {
  static CONNECTING = 0;
  static OPEN = 1;
  static CLOSED = 2;

  constructor(url) {
    this.url = url;
    this.readyState = EventSource.OPEN;
    this.listeners = new Map();
    streams.push(this);
  }

  addEventListener(name, listener) {
    if (!this.listeners.has(name)) this.listeners.set(name, []);
    this.listeners.get(name).push(listener);
  }

  close() {
    this.readyState = EventSource.CLOSED;
  }

  get closed() {
    return this.readyState === EventSource.CLOSED;
  }

  emit(name, data) {
    for (const listener of this.listeners.get(name) ?? []) listener({ data: JSON.stringify(data) });
  }

  refuse() {
    this.readyState = EventSource.CLOSED;
    for (const listener of this.listeners.get("error") ?? []) listener({});
  }
}

// As CSS.escape (CSS Object Model), for the selectors the app builds.
function escape(value) {
  return [...String(value)].map((ch, i, all) => {
    const code = ch.codePointAt(0);
    if (code === 0) return "�";
    if ((code >= 1 && code <= 0x1f) || code === 0x7f
      || (/[0-9]/.test(ch) && (i === 0 || (i === 1 && all[0] === "-")))) return `\\${code.toString(16)} `;
    if (i === 0 && ch === "-" && all.length === 1) return "\\-";
    if (code >= 0x80 || /[-_0-9A-Za-z]/.test(ch)) return ch;
    return `\\${ch}`;
  }).join("");
}

HTMLElement.prototype.scrollIntoView ??= function scrollIntoView() {};

define("window", window);
define("document", document);
define("location", location);
define("localStorage", localStorage);
define("EventSource", EventSource);
define("CSS", { escape });

// Until what is waiting (a hash change, a stream's event) has happened.
export function tick() {
  return new Promise((resolve) => setTimeout(resolve, 1));
}
