// SPDX-License-Identifier: GPL-3.0-or-later
// The app's pages by the address's fragment (app.js): the projects, a
// project, where in it; moving within a project keeps following it, and
// following the agent moves the address.

import { after, before, describe, test } from "node:test";
import assert from "node:assert/strict";
import { streams, tick } from "./support/browser.mjs";
import { all, fixture, hrefs, texts } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const view = document.getElementById("view");
const heading = () => view.querySelector(".workspace .screen-head h1")?.textContent;

async function go(hash) {
  location.hash = hash;
  await tick();
}

describe("the app", () => {
  let project;

  before(async () => {
    await go(href("puzzles", "harbour"));
    await import("../src/app.js");
    project = streams.at(-1);
    project.emit("project", fixture());
  });
  after(() => go("#/"));   // a project's page ticks until it is left

  test("opens the project the address names, where it points", () => {
    assert.equal(project.url, "/api/events/projects/tide-clock");
    assert.equal(heading(), "Low Tide");
  });

  test("moves within the project, following it still", async () => {
    await go(href("room", "pier"));
    assert.equal(heading(), "Pier");
    await go(href("state", "workshop"));
    assert.equal(heading(), "The Stopped Clock");
    assert.equal(streams.at(-1), project);
    assert.ok(!project.closed);
  });

  test("follows the agent to its newest change, and points it out there", async () => {
    const box = view.querySelector(".feed .follow input");
    box.checked = true;
    box.dispatchEvent(new window.Event("change"));
    project.emit("file.changed", { path: "items/rope.json", file: { part: "item", data: { name: "Rope", description: "Tarred." } } });
    await tick();
    assert.equal(location.hash, href("items", "rope"));
    assert.equal(heading(), "Rope");
    const shown = all(view, '[data-path="items/rope.json"]');
    assert.ok(shown.length && shown.every((e) => e.classList.contains("fresh")));
    box.checked = false;
    box.dispatchEvent(new window.Event("change"));
  });

  test("leaves the project for the projects, and lists them", async () => {
    await go("#/");
    assert.ok(project.closed);
    const projects = streams.at(-1);
    assert.equal(projects.url, "/api/events/projects");
    projects.emit("projects", { projects: [{ id: "tide-clock", title: "Clockwork Tide" }, { id: "attic-draft", title: null }] });
    assert.deepEqual(texts(view, ".projects .name"), ["attic-draft", "Clockwork Tide"]);
    assert.equal(document.querySelector("footer.status").textContent, "2 projects");
  });

  test("takes an address it can't read for the projects", async () => {
    const opened = streams.length;
    await go("#/projects/%E0%A4%A");
    assert.equal(streams.length, opened + 1);
    assert.equal(streams.at(-1).url, "/api/events/projects");
    assert.ok(view.querySelector(".studio"));
  });

  test("opens another project afresh", async () => {
    await go(href("puzzles"));
    const first = streams.at(-1);
    await go("#/projects/other/puzzles");
    assert.ok(first.closed);
    assert.equal(streams.at(-1).url, "/api/events/projects/other");
  });
});
