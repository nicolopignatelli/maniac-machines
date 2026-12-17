// SPDX-License-Identifier: GPL-3.0-or-later
// What the feed says of a file's change, by its domain's changes()
// (domains.js): one entry per thing that changed, saying which of its
// fields, and where to see it.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { changes, fixture, hrefs } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const project = fixture();
const before = (path) => structuredClone(project.files[path].data);

describe("the feed", () => {
  test("says which of the core's fields changed", () => {
    const after = { ...before("core.json"), title: "Clockwork Tides", tagline: "unlabelled" };
    delete after.cover;
    assert.deepEqual(changes(project, "overview", "core.json", before("core.json"), after),
      [{ subject: "Core", section: "Overview", detail: "changed title · removed cover", href: href() }]);
    assert.deepEqual(changes(project, "overview", "core.json", before("core.json"), { ...before("core.json"), tagline: "x" }), []);
  });

  test("says which section of the plot changed", () => {
    const after = before("story.json");
    after.outline.climax = "The bell rings at high tide.";
    after.outline.denouement = "Osk retires.";
    after.world.time = "Autumn";
    assert.deepEqual(changes(project, "story", "story.json", before("story.json"), after), [
      { subject: "Outline", section: "Plot", detail: "added denouement · changed climax", href: href("story", "outline") },
      { subject: "World", section: "Plot", detail: "added time", href: href("story", "world") }]);
  });

  test("says which chapters were added, removed, changed and reordered", () => {
    const [workshop, , tower] = before("chapters.json");
    const after = [{ ...tower, title: "The Bell Tower" }, workshop, { id: "epilogue", title: "Epilogue" }];
    assert.deepEqual(changes(project, "story", "chapters.json", before("chapters.json"), after), [
      { subject: "The Bell Tower", section: "Chapter", detail: "added title", href: href("story", "chapters", "tower") },
      { subject: "Epilogue", section: "Chapter", detail: "added", href: href("story", "chapters", "epilogue") },
      { subject: "Low Tide", section: "Chapter", detail: "removed", href: href("story", "chapters") },
      { subject: "Chapters", section: "Plot", detail: "reordered", href: href("story", "chapters") }]);
  });

  test("says a character, place, item, room or fact was added, and links to it", () => {
    for (const [domain, path, data, section, at] of [
      ["characters", "characters/gull.json", { name: "Gull" }, "Character", href("characters", "gull")],
      ["places", "places/cove.json", { name: "Cove" }, "Place", href("places", "cove")],
      ["items", "items/net.json", { name: "Net" }, "Item", href("items", "net")],
      ["rooms", "rooms/cove.json", { name: "Cove", place: "cove" }, "Room", href("room", "cove")],
      ["state", "facts/storm.json", { name: "A storm is coming" }, "Fact", href("fact", "storm")],
    ]) assert.deepEqual(changes(project, domain, path, undefined, data), [{ subject: data.name, section, detail: "added", href: at }]);
  });

  test("says one was removed, and links to where it was listed", () => {
    for (const [domain, path, section, at] of [
      ["characters", "characters/osk.json", "Character", href("characters")],
      ["places", "places/rock.json", "Place", href("places")],
      ["items", "items/rope.json", "Item", href("items")],
      ["rooms", "rooms/attic.json", "Room", href("rooms")],
      ["state", "facts/winch-fixed.json", "Fact", href("state")],
    ]) {
      const data = before(path);
      assert.deepEqual(changes(project, domain, path, data, undefined), [{ subject: data.name, section, detail: "removed", href: at }]);
    }
  });

  test("says which of their fields changed, in its words", () => {
    const changed = (domain, path, edit) => {
      const after = before(path);
      edit(after);
      return changes(project, domain, path, before(path), after)[0]?.detail;
    };
    assert.equal(changed("characters", "characters/osk.json", (c) => { c.role = "minor"; c.inner_life = { fear: "Rust" }; }),
      "added inner life · changed role");
    assert.equal(changed("places", "places/rock.json", (p) => { p.within = "town"; }), "added where it is");
    assert.equal(changed("items", "items/oil-can.json", (i) => { delete i.description; }), "removed description");
    assert.equal(changed("rooms", "rooms/quay.json", (r) => { r.exits.pop(); }), "changed exits");
    assert.equal(changed("state", "facts/osk-trusts.json", (f) => { f.says = "Osk trusts her now."; }), "changed what it says");
  });

  test("says what changed in a room's layout", () => {
    const after = before("rooms/bench.json");
    after.layout.points = [];
    assert.equal(changes(project, "rooms", "rooms/bench.json", before("rooms/bench.json"), after).length, 1);
  });

  test("says which visual section changed", () => {
    const after = before("visuals.json");
    after.palette.colours.push({ name: "Sea", rgb: "#2a6f97" });
    after.artwork.detail = "Sparse.";
    assert.deepEqual(changes(project, "visuals", "visuals.json", before("visuals.json"), after), [
      { subject: "Visual direction", section: "Visuals", detail: "changed palette", href: href("visuals", "direction") },
      { subject: "Artwork", section: "Visuals", detail: "added detail", href: href("visuals", "artwork") }]);
  });

  test("says which part of the in-game direction changed, linking to its tab", () => {
    const after = before("visuals.json");
    after.in_game.pictures.items = "Icons seen from above.";
    after.in_game.animation = "Broad.";
    delete after.in_game.interface.verbs;
    assert.deepEqual(changes(project, "visuals", "visuals.json", before("visuals.json"), after), [
      { subject: "In-game pictures", section: "Visuals", detail: "added items", href: href("visuals", "in-game", "pictures") },
      { subject: "In-game animation", section: "Visuals", detail: "changed style", href: href("visuals", "in-game", "animation") },
      { subject: "In-game interface", section: "Visuals", detail: "removed verbs", href: href("visuals", "in-game", "interface") }]);
  });

  test("says which puzzles of a chapter changed, and its chart's start and goal", () => {
    const path = "puzzles/harbour.json";
    const after = before(path);
    after.puzzles = after.puzzles.filter((p) => p.id !== "talk-ferryman");
    after.puzzles.find((p) => p.id === "fix-winch").clues = "The winch creaks.";
    after.puzzles.find((p) => p.id === "find-rope").solved_by = { verb: "use", on: { room: "pier", spot: "nets" } };
    after.puzzles.push({ id: "tie-boat", name: "Tie up the boat" });
    after.goal = "tie-boat";
    const section = "Puzzles · 2. Low Tide";
    assert.deepEqual(changes(project, "puzzles", path, before(path), after), [
      { section, subject: "Find a rope", detail: "added how it is solved", href: href("puzzles", "harbour", "find-rope") },
      { section, subject: "Fix the winch", detail: "added clues", href: href("puzzles", "harbour", "fix-winch") },
      { section, subject: "Tie up the boat", detail: "added", href: href("puzzles", "harbour", "tie-boat") },
      { section, subject: "Talk to Bram", detail: "removed", href: href("puzzles", "harbour") },
      { section, subject: "The chart", detail: "changed goal", href: href("puzzles", "harbour") }]);
  });

  test("names a chart's chapter by its id while the chapters don't have it", () => {
    const entries = changes(project, "puzzles", "puzzles/epilogue.json", undefined, { puzzles: [{ id: "wave", name: "Wave" }] });
    assert.deepEqual(entries, [{ section: "Puzzles · epilogue", subject: "Wave", detail: "added",
      href: href("puzzles", "epilogue", "wave") }]);
  });
});
