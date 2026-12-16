// SPDX-License-Identifier: GPL-3.0-or-later
// The rooms' map (domains.js): rooms laid out by the sides of their ways
// out, inside the outlines of their places, with doors, stairs and lines
// between them; at a moment of the story, lit where every player can go,
// striped where only some can, dimmed where none can; and the rooms no
// chapter reaches.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, fixture, hrefOf, hrefs, show, texts, tipOf } from "./support/fixture.mjs";

const href = hrefs("tide-clock");

const mapOf = (...at) => show(fixture(), "rooms", ...at).root;
const box = (e) => {
  const [left, top] = [parseFloat(e.style.left), parseFloat(e.style.top)];
  return { left, top, right: left + parseFloat(e.style.width), bottom: top + parseFloat(e.style.height) };
};
const roomsIn = (root) => new Map(all(root, "a.map-room").map((a) => [a.querySelector("strong").textContent, a]));
const states = (root) => Object.fromEntries([...roomsIn(root)].map(([name, a]) => [name, a.className.replace("map-room", "").trim()]));

describe("the map's layout", () => {
  test("puts each room on the side of the way that leads to it", () => {
    const rooms = new Map([...roomsIn(mapOf())].map(([name, a]) => [name, box(a)]));
    const [bench, back, attic, quay, pier, loft] = ["Workbench", "Back room", "Attic", "Quay", "Pier", "Bell loft"]
      .map((n) => rooms.get(n));
    assert.ok(back.left === bench.left && back.bottom < bench.top, "the back room is at the workbench's back");
    assert.ok(attic.left === back.left && attic.bottom < back.top, "the attic is up from the back room");
    assert.ok(quay.top === bench.top && quay.left > bench.right, "the quay is right of the workbench");
    assert.ok(pier.left === quay.left && pier.top > quay.bottom, "the pier is at the quay's front");
    assert.ok(loft.top === quay.top && loft.left > quay.right, "a way without a side takes the first free one");
  });

  test("starts a group of its own, further right, for a room reached only by travel", () => {
    const rooms = [...roomsIn(mapOf())].map(([name, a]) => [name, box(a)]);
    const lighthouse = rooms.find(([name]) => name === "Lighthouse")[1];
    const rest = rooms.filter(([name]) => name !== "Lighthouse").map(([, b]) => b.right);
    assert.ok(lighthouse.left > Math.max(...rest) + 168, "a whole column apart");
  });

  test("names on each room the place it shows part of, and links it to its screen", () => {
    const rooms = roomsIn(mapOf());
    assert.equal(rooms.get("Workbench").querySelector("small").textContent, "Osk's Workshop");
    assert.equal(rooms.get("Lighthouse").querySelector("small").textContent, "Seal Rock");
    assert.equal(hrefOf(rooms.get("Workbench")), href("room", "bench"));
  });

  test("outlines the places of several rooms around them, those within others inside them", () => {
    const root = mapOf();
    const outlines = new Map(all(root, ".map-place").map((o) => [o.querySelector("a").textContent, o]));
    assert.deepEqual([...outlines.keys()], ["Harbour Town", "The Harbour", "Osk's Workshop"]);
    assert.equal(hrefOf(outlines.get("Osk's Workshop").querySelector("a")), href("places", "workshop"));
    const rooms = roomsIn(root);
    const inside = (a, b) => a.left > b.left && a.top > b.top && a.right < b.right && a.bottom < b.bottom;
    for (const [place, names] of [["Osk's Workshop", ["Workbench", "Back room", "Attic"]], ["The Harbour", ["Quay", "Pier"]],
      ["Harbour Town", ["Workbench", "Back room", "Attic", "Quay", "Pier", "Bell loft"]]])
      for (const name of names) assert.ok(inside(box(rooms.get(name)), box(outlines.get(place))), `${name} in ${place}`);
    assert.ok(!inside(box(rooms.get("Lighthouse")), box(outlines.get("Harbour Town"))));
    assert.ok(inside(box(outlines.get("Osk's Workshop")), box(outlines.get("Harbour Town"))));
  });

  test("draws a door between rooms side by side, a stair where the way goes up or down", () => {
    const doors = all(mapOf("all", "harbour:ends"), ".map-door");
    assert.deepEqual(doors.map((d) => [d.className, tipOf(d).rows[0]]), [
      ["map-door across stair closed", "A way."],              // attic (closed), back room
      ["map-door across", "Through a curtain."],               // back room, workbench
      ["map-door", "Through the shop door."],                  // workbench, quay
      ["map-door", "A way."],                                  // bell loft, quay
      ["map-door across", "A way."],                           // pier, quay
    ]);
    assert.equal(doors[0].textContent, "↕");
  });

  test("draws a ride as a line, with an arrow where it goes one way only", () => {
    const root = mapOf("all", "harbour:ends");
    const lines = all(root, "svg.map-ways > path");
    assert.equal(lines.length, 1);
    assert.equal(lines[0].getAttribute("class"), "travel");
    assert.equal(lines[0].getAttribute("marker-end"), "url(#way)");
    assert.deepEqual(texts(root, ".map-way-label"), ["the ferry"]);
  });
});

describe("the whole game's map at a moment", () => {
  test("offers each chapter's beginning and end, the first by default", () => {
    const root = mapOf();
    assert.deepEqual(all(root, "nav.moments a").map((a) => [a.textContent, a.title, hrefOf(a)]), [
      ["begins", "Beginning of 1. The Stopped Clock", href("rooms", "all", "workshop:begins")],
      ["ends", "End of 1. The Stopped Clock", href("rooms", "all", "workshop:ends")],
      ["begins", "Beginning of 2. Low Tide", href("rooms", "all", "harbour:begins")],
      ["ends", "End of 2. Low Tide", href("rooms", "all", "harbour:ends")],
      ["begins", "Beginning of 3. tower", href("rooms", "all", "tower:begins")],
      ["ends", "End of 3. tower", href("rooms", "all", "tower:ends")]]);
    const on = (r) => all(r, "nav.moments a.on").map((a) => a.title);
    assert.deepEqual(on(root), ["Beginning of 1. The Stopped Clock"]);
    assert.deepEqual(on(mapOf("all", "someday")), ["Beginning of 1. The Stopped Clock"]);
  });

  test("steps from moment to moment with the arrow keys", () => {
    const after = (key) => {   // what pressing `key` on the track picks, from the end of chapter 1
      const track = mapOf("all", "workshop:ends").querySelector("nav.moments");
      const clicked = [];
      for (const a of track.querySelectorAll("a"))
        a.addEventListener("click", (e) => { e.preventDefault(); clicked.push(a.title); });
      const event = new window.Event("keydown", { bubbles: true, cancelable: true });   // the page's, not Node's
      event.key = key;
      track.dispatchEvent(event);
      return clicked;
    };
    assert.deepEqual(after("ArrowRight"), ["Beginning of 2. Low Tide"]);
    assert.deepEqual(after("ArrowLeft"), ["Beginning of 1. The Stopped Clock"]);
    assert.deepEqual(after("Enter"), []);
  });

  test("lays the moments out under the spine: a cell under each chapter, and one under the whole game", () => {
    const root = mapOf();
    const track = root.querySelector("nav.moments");
    assert.equal(track.previousElementSibling, root.querySelector("nav.spine"));
    assert.deepEqual([...track.children].map((c) => [c.className, c.querySelectorAll("a").length]),
      [["slot", 0], ["cell", 2], ["cell", 2], ["cell", 2]]);
  });

  test("lights the rooms every player reaches, dims the others, and closes the ways into them", () => {
    const root = mapOf("all", "workshop:begins");
    assert.deepEqual(states(root), { Attic: "closed", "Back room": "reached", Workbench: "reached", Lighthouse: "closed",
      "Bell loft": "closed", Pier: "closed", Quay: "closed" });
    const door = all(root, ".map-door").find((d) => tipOf(d).rows[0] === "Through the shop door.");
    assert.match(door.className, /closed/);
    assert.match(root.querySelector("svg.map-ways > path").getAttribute("class"), /closed/);
    assert.deepEqual(tipOf(roomsIn(root).get("Quay")).rows, ["The player can't go here at this moment."]);
  });

  test("stripes the rooms only some players reach", () => {
    const root = mapOf("all", "harbour:ends");
    assert.deepEqual(states(root), { Attic: "closed", "Back room": "reached", Workbench: "reached", Lighthouse: "some",
      "Bell loft": "reached", Pier: "reached", Quay: "reached" });
    assert.deepEqual(tipOf(roomsIn(root).get("Lighthouse")).rows,
      ["Only some players can go here at this moment: those who did something optional."]);
    assert.doesNotMatch(root.querySelector("svg.map-ways > path").getAttribute("class"), /closed/);
  });

  test("doesn't know where the player can go in a chapter the map didn't play", () => {
    const root = mapOf("all", "tower:begins");
    assert.ok(Object.values(states(root)).every((s) => s === "unknown"));
    assert.deepEqual(tipOf(roomsIn(root).get("Bell loft")).rows, ["Not known: a chapter before this one has a problem."]);
  });

  test("lists the rooms no chapter reaches", () => {
    const panel = all(mapOf(), "section.panel").find((p) => p.querySelector("h3")?.textContent === "No chapter reaches these rooms yet");
    assert.deepEqual(all(panel, "a").map((a) => [a.textContent, hrefOf(a)]), [["Attic", href("room", "attic")]]);
  });

  test("shows the rooms alone before the puzzles are mapped", () => {
    const project = fixture();
    project.puzzles = { chapters: [] };
    const { root } = show(project, "rooms");
    assert.equal(root.querySelector("nav.moments"), null);
    assert.equal(roomsIn(root).size, 7);
    assert.ok(Object.values(states(root)).every((s) => s === ""));
    assert.ok(!texts(root, "h3").includes("No chapter reaches these rooms yet"));
  });

  test("says when there are no rooms", () => {
    const project = fixture();
    for (const path of Object.keys(project.files)) if (path.startsWith("rooms/")) delete project.files[path];
    assert.deepEqual(texts(show(project, "rooms").root, ".none"), ["No rooms yet."]);
  });
});

describe("a chapter's map", () => {
  test("shows the rooms the player reaches in it, and those of the places its puzzles need", () => {
    // The attic is never reached in the first chapter, but its place, the workshop, is needed there.
    assert.deepEqual([...roomsIn(mapOf("workshop")).keys()].sort(), ["Attic", "Back room", "Pier", "Quay", "Workbench"]);
    assert.deepEqual([...roomsIn(mapOf("harbour")).keys()].sort(),
      ["Back room", "Bell loft", "Lighthouse", "Pier", "Quay", "Workbench"]);
  });

  test("looks at its beginning, during it and its end, the beginning by default", () => {
    assert.deepEqual(texts(mapOf("workshop"), "nav.moments a.on"), ["Beginning"]);
    assert.deepEqual(states(mapOf("workshop")), { Attic: "closed", "Back room": "reached", Workbench: "reached",
      Pier: "closed", Quay: "closed" });
    assert.deepEqual(texts(mapOf("workshop", "during"), "nav.moments a.on"), ["During"]);
    assert.deepEqual(states(mapOf("workshop", "during")), { Attic: "closed", "Back room": "reached", Workbench: "reached",
      Pier: "reached", Quay: "reached" });
    assert.equal(states(mapOf("harbour", "during")).Lighthouse, "some");
  });

  test("leaves out the rooms no chapter reaches", () => {
    assert.ok(!texts(mapOf("harbour"), "h3").includes("No chapter reaches these rooms yet"));
  });

  test("shows a chapter the map didn't play by the places its puzzles need, not known", () => {
    assert.deepEqual(states(mapOf("tower")), { "Bell loft": "unknown" });
  });

  test("says when the chapter has no rooms", () => {
    const project = fixture();
    project.puzzles.chapters[2].conditions = [];
    assert.deepEqual(texts(show(project, "rooms", "tower").root, ".none"), ["No rooms in this chapter yet."]);
  });
});
