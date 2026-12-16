// SPDX-License-Identifier: GPL-3.0-or-later
// A chapter's chart (domains.js): its start on top, with what the chapter
// receives from those before it; its puzzles in rows, each below what it
// comes after; the arrows between them; and a puzzle's own screen.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, changes, fixture, hrefOf, hrefs, show, texts } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const NODE = { width: 240, height: 88, column: 264, row: 128 };   // as domains.js draws them

const chartOf = (project, chapter) => show(project, "puzzles", chapter).root.querySelector(".chart");
const nodes = (chart) => new Map(all(chart, ".node:not(.start)")
  .map((n) => [n.querySelector("strong").textContent, n]));
const at = (node) => [parseFloat(node.style.left), parseFloat(node.style.top)];

describe("a chapter's chart", () => {
  test("puts each puzzle a row below the lowest of what it comes after", () => {
    const chart = chartOf(fixture(), "harbour");
    const rows = [...nodes(chart)].map(([name, n]) => [name, at(n)[1] / NODE.row]);
    assert.deepEqual(rows, [["Find a rope", 1], ["Talk to Bram", 1], ["Fix the winch", 2], ["Ring the bell", 3]]);
    assert.equal(at(chart.querySelector(".node.start"))[1], 0);
    assert.equal(parseFloat(chart.style.height), 3 * NODE.row + NODE.height);
  });

  test("puts puzzles side by side in a row, under what they come after, the start in the middle", () => {
    const chart = chartOf(fixture(), "harbour");
    const left = new Map([...nodes(chart)].map(([name, n]) => [name, at(n)[0]]));
    assert.deepEqual([...left], [["Find a rope", 0], ["Talk to Bram", NODE.column], ["Fix the winch", NODE.column / 2],
      ["Ring the bell", NODE.column / 2]]);
    assert.equal(at(chart.querySelector(".node.start"))[0], NODE.column / 2);
    assert.equal(parseFloat(chart.style.width), 2 * NODE.column - (NODE.column - NODE.width));
  });

  test("draws an arrow from each puzzle to each that comes after it, and from the start to those it frees", () => {
    const chart = chartOf(fixture(), "harbour");
    const paths = all(chart, "svg path[marker-end]");
    assert.equal(paths.length, 6);
    assert.ok(paths.every((p) => p.getAttribute("marker-end") === "url(#arrowhead)"));
  });

  test("takes an arrow that passes a row down the gap nearest its ends", () => {
    const chart = chartOf(fixture(), "harbour");
    const lanes = all(chart, "svg path[marker-end]").map((p) => p.getAttribute("d")).filter((d) => d.includes(" L"));
    // Find a rope and Talk to Bram to Ring the bell, past Fix the winch: each down the gap on its own side.
    const yb = 2 * NODE.row + NODE.height + 12;
    assert.deepEqual(lanes.map((d) => d.match(/L(\S+) (\S+)/).slice(1).map(Number)),
      [[NODE.width / 2, yb], [NODE.column + NODE.width / 2, yb]]);
  });

  test("marks the goal, and the puzzles some ways through the chapter skip", () => {
    const harbour = nodes(chartOf(fixture(), "harbour"));
    assert.equal(harbour.get("Ring the bell").className, "node goal");
    assert.deepEqual(texts(harbour.get("Ring the bell"), "small"), ["Completes the chapter"]);
    const workshop = nodes(chartOf(fixture(), "workshop"));
    assert.equal(workshop.get("Polish the bell").className, "node optional");
    assert.equal(workshop.get("Find the key").className, "node");
  });

  test("shows on each puzzle what it needs, and links it to its screen", () => {
    const node = nodes(chartOf(fixture(), "harbour")).get("Fix the winch");
    assert.equal(hrefOf(node), href("puzzles", "harbour", "fix-winch"));
    assert.deepEqual(all(node, ".tags .tag").map((t) => [t.className, t.textContent]),
      [["tag items", "Mainspring"], ["tag items", "Rope"]]);
  });

  test("shows on the start what it gives", () => {
    const start = chartOf(fixture(), "workshop").querySelector(".node.start");
    assert.deepEqual(texts(start, "small"), ["The chapter starts"]);
    assert.deepEqual(texts(start, ".tags .tag"), ["Oil can", "Osk's Workshop", "Use", "Open", "Give", "Wren"]);
    assert.equal(start.querySelector(".received"), null);
  });

  test("draws, until the map has it, a new puzzle in the first row", () => {
    const project = fixture();
    project.files["puzzles/harbour.json"].data.puzzles.push({ id: "sweep", name: "Sweep the quay" });
    assert.equal(at(nodes(chartOf(project, "harbour")).get("Sweep the quay"))[1], NODE.row);
  });

  test("draws a chart the map doesn't have yet", () => {
    const project = fixture();
    project.puzzles.chapters = project.puzzles.chapters.filter((c) => c.chapter !== "harbour");
    assert.equal(nodes(chartOf(project, "harbour")).size, 4);
  });
});

describe("what a chapter receives from those before it", () => {
  const received = (project, chapter) => all(chartOf(project, chapter), ".node.start .received .tag")
    .map((t) => [t.textContent, t.className, t.title]);

  test("is on its start, dashed, each from the last puzzle before it that gives it", () => {
    assert.deepEqual(received(fixture(), "harbour"), [
      ["Mainspring", "tag items incoming", "From 1. The Stopped Clock, Open the case"],
      ["The Harbour", "tag places incoming", "From 1. The Stopped Clock, Open the case"]]);
    assert.deepEqual(received(fixture(), "tower"), [
      ["Mainspring", "tag items incoming", "From 1. The Stopped Clock, Open the case"],
      ["Bell Tower", "tag places incoming", "From 2. Low Tide, Ring the bell"],
      ["The bell shines", "tag facts incoming", "From 1. The Stopped Clock, Polish the bell"]]);
  });

  test("is only what its puzzles need that neither its start nor its puzzles give", () => {
    const names = received(fixture(), "harbour").map(([name]) => name);
    for (const not of ["Oil can", "Bram", "Rope"]) assert.ok(!names.includes(not), not);
  });

  test("names an earlier chapter's beginning, or no chapter when none gave it", () => {
    const project = fixture();
    const tower = project.puzzles.chapters[2];
    tower.conditions.push({ kind: "items", id: "oil-can", at_start: "never", at_end: null, start_gives: false,
      start_takes: false, made_so_by: [], needed_by: ["wind-clock"], taken_by: [] });
    tower.conditions.push({ kind: "items", id: "compass", at_start: "never", at_end: null, start_gives: false,
      start_takes: false, made_so_by: [], needed_by: ["wind-clock"], taken_by: [] });
    const titles = new Map(received(project, "tower").map(([name, , title]) => [name, title]));
    assert.equal(titles.get("Oil can"), "From 1. The Stopped Clock, its beginning");
    assert.equal(titles.get("Compass"), "From an earlier chapter");
  });

  test("comes with a note on what the dashes mean", () => {
    const note = (chapter) => show(fixture(), "puzzles", chapter).root.querySelector(".chart-note");
    assert.ok(note("harbour"));
    assert.equal(note("workshop"), null);
  });
});

describe("a chapter's screen among the puzzles", () => {
  test("says its goal and the puzzle that completes it", () => {
    const { root } = show(fixture(), "puzzles", "harbour");
    const fields = new Map(all(root, ".field").map((f) => [f.querySelector("h4").textContent, f]));
    assert.equal(fields.get("Goal").textContent.trim(), "GoalRing the harbour bell.");
    assert.equal(hrefOf(fields.get("Completed by").querySelector("a")), href("puzzles", "harbour", "ring-bell"));
  });

  test("says when there are no puzzles yet", () => {
    const project = fixture();
    delete project.files["puzzles/harbour.json"];
    const { root } = show(project, "puzzles", "harbour");
    assert.ok(texts(root, ".none").includes("No puzzles yet."));
    assert.ok(texts(root, ".none").includes("No puzzle completes it yet."));
  });
});

describe("the whole game's puzzles", () => {
  test("are every chapter's chart, in the story's order, each showing its file", () => {
    const { root } = show(fixture(), "puzzles");
    const bands = all(root, "section.panel");
    assert.deepEqual(bands.map((b) => b.dataset.path), ["puzzles/workshop.json", "puzzles/harbour.json", "puzzles/tower.json"]);
    assert.ok(bands.every((b) => b.querySelector(".chart")));
  });
});

describe("a puzzle's screen", () => {
  const fields = (root) => new Map(all(root, ".field").map((f) => [f.querySelector("h4").textContent, f]));

  test("says what it comes after and what comes after it", () => {
    const { root } = show(fixture(), "puzzles", "harbour", "find-rope");
    assert.deepEqual(texts(fields(root).get("After"), "li"), ["The chapter's start"]);
    assert.deepEqual(all(fields(root).get("Before"), "a").map(hrefOf),
      [href("puzzles", "harbour", "fix-winch"), href("puzzles", "harbour", "ring-bell")]);
    assert.ok(texts(root, "p").includes("It is solved on every way through the chapter."));
  });

  test("says when it completes the chapter, or is optional", () => {
    const goal = show(fixture(), "puzzles", "harbour", "ring-bell").root;
    assert.ok(texts(goal, "p").includes("It completes the chapter."));
    const optional = show(fixture(), "puzzles", "workshop", "polish-bell").root;
    assert.ok(texts(optional, "p").includes("It is optional: solved on some ways through the chapter, not all."));
  });

  test("says how the player solves it, as they say it to the game, linking its room", () => {
    const how = (project, chapter, id) => fields(show(project, "puzzles", chapter, id).root).get("How the player solves it")
      .querySelector("p");
    assert.equal(how(fixture(), "workshop", "oil-gears").textContent, "Use Oil can with Clock, in Workbench");
    assert.equal(hrefOf(how(fixture(), "workshop", "oil-gears").querySelector("a")), href("room", "bench"));
    assert.equal(how(fixture(), "workshop", "open-case").textContent, "Open Clock, in Workbench");
    const project = fixture();
    const puzzles = project.files["puzzles/harbour.json"].data.puzzles;
    puzzles[1].solved_by = { verb: "give", item: "rope", on: { room: "pier", spot: "bram" } };
    assert.equal(how(project, "harbour", "talk-ferryman").textContent, "Give Rope to bram, in Pier");
    assert.ok(how(fixture(), "harbour", "find-rope").textContent.startsWith("Not said yet"));
  });

  test("says when the player solves it in the inventory, on an item they carry", () => {
    const project = fixture();
    project.files["puzzles/harbour.json"].data.puzzles[2].solved_by = { verb: "use", item: "rope", on: { item: "spring" } };
    const how = fields(show(project, "puzzles", "harbour", "fix-winch").root).get("How the player solves it").querySelector("p");
    assert.equal(how.textContent, "Use Rope with Mainspring, in the inventory");
    assert.equal(how.querySelector("a"), null);
  });

  test("tags an item given by number with how many, and an item lying at a spot with where", () => {
    const project = fixture();
    const puzzle = project.files["puzzles/harbour.json"].data.puzzles[0];
    puzzle.gives = { items: [{ id: "rope", count: 3 }], lying: ["bench/oil"] };
    puzzle.repeatable = true;
    const root = show(project, "puzzles", "harbour", "find-rope").root;
    const gives = all(root, ".field").find((f) => f.querySelector("h4").textContent === "Gives");
    assert.deepEqual(all(gives, "a").map((a) => [a.textContent, hrefOf(a), a.className]), [
      ["Rope ×3", href("items", "rope"), "tag items"], ["Oil can at Oil can, Workbench", href("room", "bench"), "tag lying"]]);
    assert.ok(texts(root, "p").includes("The player can solve it again and again, as long as what it needs is so."));
  });

  test("says when the player solves it on a character, and tags a character given at a point", () => {
    const project = fixture();
    const puzzle = project.files["puzzles/harbour.json"].data.puzzles[1];
    puzzle.solved_by = { verb: "give", item: "rope", on: { character: "ferryman" } };
    puzzle.gives.characters = [{ id: "ferryman", room: "pier", point: "end" }];
    const root = show(project, "puzzles", "harbour", "talk-ferryman").root;
    const field = (name) => all(root, ".field").find((f) => f.querySelector("h4").textContent === name);
    assert.equal(field("How the player solves it").querySelector("p").textContent, "Give Rope to Bram");
    assert.ok(texts(field("Gives"), "a").includes("Bram (at end, Pier)"));
  });

  test("links what it needs, gives and takes to their screens", () => {
    const { root } = show(fixture(), "puzzles", "harbour", "ring-bell");
    const linked = (name) => all(fields(root).get(name), "a").map((a) => [a.textContent, hrefOf(a)]);
    assert.deepEqual(linked("Needs"), [["Rope", href("items", "rope")], ["The winch is fixed", href("fact", "winch-fixed")],
      ["The ferry is ready", href("fact", "ferry-ready")]]);
    assert.deepEqual(linked("Gives"), [["Bell Tower", href("places", "tower")]]);
    assert.deepEqual(linked("Takes"), [["Rope", href("items", "rope")]]);
  });

  test("says in full, on hover, what a fact it needs says", () => {
    const { root } = show(fixture(), "puzzles", "workshop", "open-case");
    const fact = all(root, "a.tag.facts")[0];
    assert.equal(fact.title, "Osk believes Wren can mend the clock.");
  });
});

describe("an event", () => {
  const withEvent = () => {
    const project = fixture();
    project.files["puzzles/harbour.json"].data.events = [{ id: "tide", name: "The tide comes in", delay: 30, repeat: true,
      description: "The water rises over the pier.", needs: { facts: ["winch-fixed"] }, gives: { facts: ["ferry-ready"] } }];
    project.puzzles.chapters[1].puzzles.push({ id: "tide", after: ["fix-winch"], start: false, goal: false, event: true,
      solved: "some" });
    return project;
  };

  test("stands in its chapter's chart, saying it happens by itself, under what gives what it needs", () => {
    const chart = show(withEvent(), "puzzles", "harbour").root.querySelector(".chart");
    const node = all(chart, ".node").find((n) => n.querySelector("strong")?.textContent === "The tide comes in");
    assert.ok(node.classList.contains("event"));
    assert.ok(texts(node, "small").includes("Happens by itself"));
    assert.equal(hrefOf(node), href("puzzles", "harbour", "tide"));
  });

  test("has a screen: that the game makes it happen, when, how often, and what it changes", () => {
    const { root, crumbs } = show(withEvent(), "puzzles", "harbour", "tide");
    assert.equal(root.querySelector(".screen-head .overline").textContent, "Event");
    assert.deepEqual(crumbs.at(-1), ["The tide comes in"]);
    const fields = new Map(all(root, ".field").map((f) => [f.querySelector("h4").textContent, f.querySelector("p, .tags")?.textContent]));
    assert.equal(fields.get("When"), "30 seconds of play after what it needs is so");
    assert.equal(fields.get("How often"), "Again each time what it needs is so again");
    assert.equal(fields.get("Gives"), "The ferry is ready");
    assert.ok(texts(root, "p").includes("It happens on some ways through the chapter, not all."));
  });

  test("is in the feed of its chapter's changes", () => {
    const before = fixture().files["puzzles/harbour.json"].data;
    const after = withEvent().files["puzzles/harbour.json"].data;
    assert.deepEqual(changes(fixture(), "puzzles", "puzzles/harbour.json", before, after),
      [{ section: "Puzzles · 2. Low Tide", subject: "The tide comes in", detail: "added", href: href("puzzles", "harbour", "tide") }]);
  });
});
