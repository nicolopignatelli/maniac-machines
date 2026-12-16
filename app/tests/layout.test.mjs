// SPDX-License-Identifier: GPL-3.0-or-later
// A room's layout, drawn on its screen (domains.js): its floor, the layers
// in front of characters, its spots by kind with where the player stands,
// its points and where each screen ends, all as proportions of the room.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, fixture, hrefOf, hrefs, show, texts, tipOf } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const HEIGHT = 340;                       // as domains.js draws a room
const WIDTH = Math.round(HEIGHT * 2 * 1.6);   // two screens of 16 by 10

const drawingOf = (project = fixture(), room = "bench") => show(project, "room", room).root.querySelector("svg.layout");
const numbers = (e, ...names) => names.map((n) => Math.round(Number(e.getAttribute(n)) * 100) / 100);
const corners = (polygon) => polygon.getAttribute("points").split(" ")
  .map((p) => p.split(",").map((n) => Math.round(Number(n) * 100) / 100));

describe("a room's layout", () => {
  test("is drawn as wide as its screens, with a line where each screen ends", () => {
    const drawing = drawingOf();
    assert.deepEqual(numbers(drawing.querySelector("rect.room-edge"), "width", "height"), [WIDTH, HEIGHT]);
    assert.equal(drawing.getAttribute("viewBox"), `-1 -1 ${WIDTH + 2} ${HEIGHT + 2}`);
    assert.deepEqual(all(drawing, "line.screen-edge").map((l) => numbers(l, "x1", "x2")), [[WIDTH / 2, WIDTH / 2]]);
    const narrow = fixture();
    narrow.files["rooms/bench.json"].data.layout.screens = 1;
    assert.equal(all(drawingOf(narrow), "line.screen-edge").length, 0);
  });

  test("draws its floor, saying how big characters are on it and where it is closed", () => {
    const floors = all(drawingOf(), "g.floor");
    assert.deepEqual(floors.map((g) => g.getAttribute("class")), ["floor", "floor closed"]);
    assert.deepEqual(corners(floors[0].querySelector("polygon")), [[0, 238], [WIDTH, 238], [WIDTH, HEIGHT], [0, HEIGHT]]);
    assert.deepEqual(texts(drawingOf(), "g.floor text"), ["60% → 100%", "closed · 50%"]);
    assert.deepEqual(numbers(floors[0].querySelector("text"), "x", "y"), [WIDTH / 2, (238 + HEIGHT) / 2]);
    assert.deepEqual(tipOf(floors[0]), { title: "Floor", rows: ["Where characters walk.",
      ["How big characters are", ["60% → 100%"]]] });
    assert.equal(tipOf(floors[1]).rows[0], "Closed when the game begins: nobody walks here until the game opens it.");
  });

  test("says when a closed floor keeps out only the player", () => {
    const project = fixture();
    project.files["rooms/bench.json"].data.layout.floor[1].only_the_player = true;
    assert.equal(tipOf(all(drawingOf(project), "g.floor")[1]).rows[0],
      "Closed to the player's character when the game begins, until the game opens it; others walk here.");
  });

  test("draws the layers in front of characters", () => {
    const layer = drawingOf().querySelector("g.layer");
    assert.deepEqual(corners(layer.querySelector("polygon"))[0], [Math.round(0.1 * WIDTH * 100) / 100, 204]);
    assert.equal(tipOf(layer).title, "The workbench");
  });

  test("draws each spot by its kind, a way out and an item opening their screens", () => {
    const spots = all(drawingOf(), ".spot");
    assert.deepEqual(spots.map((s) => [s.getAttribute("class"), s.querySelector("text").textContent, hrefOf(s) ?? null]), [
      ["spot exit", "Curtain", href("room", "back-room")],
      ["spot item", "Oil can", href("items", "oil-can")],
      ["spot fixture", "Clock", null],
      ["spot scenery", "Window", null]]);
    assert.deepEqual(numbers(spots[0].querySelector("rect"), "x", "y", "width", "height"),
      [Math.round(0.05 * WIDTH * 100) / 100, 85, Math.round(0.1 * WIDTH * 100) / 100, 170]);
  });

  test("marks where the player stands to use a spot, and the way they face", () => {
    const [curtain, oil, clock, window_] = all(drawingOf(), ".spot");
    const stand = [Math.round(0.1 * WIDTH * 100) / 100, 272];
    assert.deepEqual(numbers(curtain.querySelector("circle"), "cx", "cy"), stand);
    assert.deepEqual(numbers(curtain.querySelector("line"), "x1", "y1", "x2", "y2"), [...stand, stand[0], 272 - 12]);
    const [x1, , x2] = numbers(oil.querySelector("line"), "x1", "y1", "x2");
    assert.equal(x2, x1 - 12);
    assert.ok(clock.querySelector("circle") && !clock.querySelector("line"), "standing, facing no way in particular");
    assert.equal(window_.querySelector("circle"), null);
  });

  test("says on hover what each spot is", () => {
    const tips = all(drawingOf(), ".spot").map(tipOf);
    assert.deepEqual(tips, [
      { title: "Curtain", rows: [["A way out to", ["Back room"]], "The player stands at the dot to use it, facing back."] },
      { title: "Oil can", rows: [["An item lying here", ["Oil can", "from the start"]],
        "The player stands at the dot to use it, facing left."] },
      { title: "Clock", rows: ["Part of the room, to look at or use.", ["How it can look", ["stopped", "ticking"]],
        ["Puzzles solved here", ["Oil the gears: Use Oil can with Clock", "Open the case: Open Clock"]],
        "The player stands at the dot to use it."] },
      { title: "Window", rows: ["Scenery: it changes how it looks, but can't be clicked."] }]);
  });

  test("marks its named points", () => {
    const point = drawingOf().querySelector("g.point");
    assert.equal(point.querySelector("text").textContent, "door");
    assert.deepEqual(numbers(point.querySelector("text"), "x", "y"), [Math.round((0.95 * WIDTH + 8) * 100) / 100, 289 + 4]);
  });

  test("comes with a legend", () => {
    const legend = show(fixture(), "room", "bench").root.querySelector(".layout-legend");
    assert.equal(all(legend, ".swatch").length, 7);
  });

  test("lists the puzzles solved in the room, each with how and in which chapter", () => {
    const panel = all(show(fixture(), "room", "bench").root, ".panel")
      .find((p) => p.querySelector("h3")?.textContent === "Puzzles solved here");
    assert.deepEqual(all(panel, "li a").map((a) => [a.textContent, hrefOf(a)]),
      [["Oil the gears", href("puzzles", "workshop", "oil-gears")], ["Open the case", href("puzzles", "workshop", "open-case")]]);
    assert.deepEqual(texts(panel, "li p"), ["Use Oil can with Clock · 1. The Stopped Clock", "Open Clock · 1. The Stopped Clock"]);
    const none = all(show(fixture(), "room", "quay").root, ".panel")
      .find((p) => p.querySelector("h3")?.textContent === "Puzzles solved here");
    assert.deepEqual(texts(none, ".none"), ["No puzzle says it is solved here yet."]);
  });

  test("lists the characters placed in the room, and at which point, on its screen and its point", () => {
    const project = fixture();
    project.files["puzzles/workshop.json"].data.start.gives.characters = [{ id: "osk", room: "bench", point: "door" }];
    project.files["puzzles/harbour.json"].data.puzzles[1].gives.characters = [{ id: "osk", room: "bench", point: "door" }];
    const { root } = show(project, "room", "bench");
    const panel = all(root, ".panel").find((p) => p.querySelector("h3")?.textContent === "Characters here");
    assert.deepEqual(texts(panel, "li p"), ["At door · as 1. The Stopped Clock begins",
      "At door · once Talk to Bram is solved (2. Low Tide)"]);
    assert.equal(hrefOf(panel.querySelector("li a")), href("characters", "osk"));
    assert.deepEqual(tipOf(root.querySelector("g.point")).rows[1], ["Characters placed here", ["Old Osk"]]);
    const none = all(show(fixture(), "room", "bench").root, ".panel").find((p) => p.querySelector("h3")?.textContent === "Characters here");
    assert.deepEqual(texts(none, ".none"), ["No chapter's start or puzzle places a character here yet."]);
  });

  test("says when a room has no layout yet", () => {
    const { root } = show(fixture(), "room", "quay");
    assert.equal(root.querySelector("svg.layout"), null);
    assert.ok(texts(root, ".none").some((t) => t.startsWith("No layout yet")));
  });
});
