// SPDX-License-Identifier: GPL-3.0-or-later
// How the game is played (domains.js): the decisions on what they qualify (an
// event's clock, an item held in common), whom the player can play as the
// story goes, characters following someone, and who holds what only where
// there is more than one to hold it.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { DOMAINS } from "../src/domains.js";
import { all, changes, condition, fixture, hrefOf, hrefs, show, texts } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const labels = (project, ...at) => texts(show(project, "state", ...at).root, ".timeline-label a");

describe("decisions on what they qualify", () => {
  const fieldIn = (root, label) => all(root, ".field").find((f) => f.querySelector("h4").textContent === label);
  const withEvent = (event) => {
    const project = fixture();
    project.files["puzzles/harbour.json"].data.events = [{ id: "tide", name: "The tide comes in", ...event }];
    project.puzzles.chapters[1].puzzles.push({ id: "tide", after: [], start: false, goal: false, event: true, solved: "always" });
    return project;
  };

  test("an event that happens after a while shows its clock as a setting", () => {
    const tide = (event) => show(withEvent(event), "puzzles", "harbour", "tide").root;
    assert.equal(fieldIn(tide({}), "Clock"), undefined);
    assert.equal(fieldIn(tide({ delay: 30 }), "Clock").querySelector("p.none").textContent, "Not set");
    const clock = fieldIn(tide({ delay: 30, clock: "stops" }), "Clock");
    assert.deepEqual(texts(clock, ".setting li"), ["Runs", "Stops"]);
    assert.deepEqual(texts(clock, ".setting li.on"), ["Stops"]);
  });

  test("an item held in common says so", () => {
    const project = fixture();
    assert.equal(fieldIn(show(project, "items", "rope").root, "Shared"), undefined);
    project.files["items/rope.json"].data.shared = true;
    assert.equal(fieldIn(show(project, "items", "rope").root, "Shared").textContent, "SharedYes");
  });

  test("are in the feed as they change", () => {
    const before = withEvent({ delay: 30 }).files["puzzles/harbour.json"].data;
    const after = structuredClone(before);
    after.events[0].clock = "runs";
    assert.deepEqual(changes(fixture(), "puzzles", "puzzles/harbour.json", before, after).map((c) => c.detail), ["added clock"]);
    assert.deepEqual(changes(fixture(), "items", "items/rope.json", { name: "Rope" }, { name: "Rope", shared: true })
      .map((c) => c.detail), ["added shared"]);
  });

  test("leave no rules of play in the rail", () => {
    assert.ok(!DOMAINS.some((d) => d.id === "play"));
  });
});

describe("whom the player can play", () => {
  test("is among what is so, in the state", () => {
    const project = fixture();
    project.puzzles.chapters[0].conditions.push(condition("playable", "wren", { at_start: "always", at_end: "always",
      start_gives: true }));
    assert.ok(labels(project).includes("Wren"));
    assert.equal(hrefOf(all(show(project, "state").root, ".timeline-label a").find((a) => a.textContent === "Wren")),
      href("characters", "wren"));
  });

  test("leaves who holds what out while there is one protagonist, and shows it with several", () => {
    const project = fixture();
    project.puzzles.chapters[0].conditions.push(condition("holds", "wren:spring", { at_end: "always" }));
    assert.ok(!labels(project).includes("Mainspring (Wren)"));
    project.files["characters/osk.json"].data.role = "protagonist";
    assert.ok(labels(project).includes("Mainspring (Wren)"));
  });
});

describe("a character following someone", () => {
  test("is tagged with whom, and stands, in the state, with them", () => {
    const project = fixture();
    project.files["puzzles/harbour.json"].data.start.gives.characters = [{ id: "ferryman", with: "wren" }];
    project.puzzles.chapters[1].conditions.push(condition("positions", "ferryman@with/wren", { at_start: "always" }));
    const start = show(project, "puzzles", "harbour").root.querySelector(".node.start");
    assert.ok(texts(start, ".tag").includes("Bram (with Wren)"));
    const row = all(show(project, "state").root, ".timeline-label a").find((a) => a.textContent === "Bram with Wren");
    assert.equal(hrefOf(row), href("characters", "wren"));
  });
});
