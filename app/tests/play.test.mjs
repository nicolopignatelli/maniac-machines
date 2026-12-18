// SPDX-License-Identifier: GPL-3.0-or-later
// How the game is played (domains.js): its rules of play, whom the player can
// play as the story goes, characters following someone, and who holds what
// only where there is more than one to hold it.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, changes, condition, fixture, hrefOf, hrefs, show, texts } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const labels = (project, ...at) => texts(show(project, "state", ...at).root, ".timeline-label a");

describe("the rules of play", () => {
  test("show each rule as a setting, its options in a row and the chosen one marked, or not set", () => {
    const project = fixture();
    const field = (label) => all(show(project, "play").root, ".field").find((f) => f.querySelector("h4").textContent === label);
    assert.equal(show(project, "play").crumbs, undefined, "the domain's own name is its only crumb");
    assert.equal(field("Inventory").querySelector("p.none").textContent, "Not set");
    project.files["play.json"] = { part: "play", data: { inventory: "shared", clock: "stops" } };
    assert.deepEqual(texts(field("Inventory"), ".setting li"), ["Each", "Shared"]);
    assert.deepEqual(texts(field("Inventory"), ".setting li.on"), ["Shared"]);
    assert.deepEqual(texts(field("Clock"), ".setting li"), ["Runs", "Stops"]);
    assert.deepEqual(texts(field("Clock"), ".setting li.on"), ["Stops"]);
  });

  test("are in the feed as they change", () => {
    assert.deepEqual(changes(fixture(), "play", "play.json", { inventory: "each" }, { inventory: "shared", clock: "runs" }),
      [{ subject: "Rules", section: "Rules", detail: "added clock · changed inventory", href: href("play") }]);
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
