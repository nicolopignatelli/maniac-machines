// SPDX-License-Identifier: GPL-3.0-or-later
// A project's page (project.js), fed by its scope of live updates: the rail
// of its domains, the trail, the status line, the feed of what changed, and
// following the agent wherever the feed's newest entry points.

import { afterEach, beforeEach, describe, test } from "node:test";
import assert from "node:assert/strict";
import { showProject } from "../src/project.js";
import { streams, tick } from "./support/browser.mjs";
import { all, fixture, hrefOf, hrefs, texts } from "./support/fixture.mjs";

const href = hrefs("tide-clock");
const view = document.getElementById("view");
const crumbs = () => all(document, ".bar .crumbs > *").map((e) => [e.textContent, hrefOf(e) ?? null]);
const rail = () => new Map(all(view, ".rail .domains a[data-domain]").map((a) => [a.dataset.domain, a]));
const feed = () => all(view, ".feed .entries a").map((a) => [a.querySelector("strong").textContent,
  a.querySelector(".detail").textContent, hrefOf(a)]);

let page;
function open(domain, ...at) {
  page = showProject(view, "tide-clock", domain, at);
  const stream = streams.at(-1);
  stream.emit("project", fixture());
  return stream;
}

beforeEach(() => {
  localStorage.clear();
  location.hash = "";
});
afterEach(() => page?.leave());

describe("a project's page", () => {
  test("follows the project's scope of live updates", () => {
    const stream = open();
    assert.equal(stream.url, "/api/events/projects/tide-clock");
    page.leave();
    assert.ok(stream.closed);
    page = null;
  });

  test("shows the trail, and the project in the window's title", () => {
    open("puzzles", "harbour");
    assert.deepEqual(crumbs(), [["Studio", "#/"], ["Clockwork Tide", href()], ["Puzzles", href("puzzles")],
      ["2. Low Tide", null]]);
    assert.equal(document.title, "2. Low Tide · Puzzles · Clockwork Tide · Maniac Machines Studio");
  });

  test("shows a hidden domain's screen under the domain it is part of", () => {
    open("room", "bench");
    assert.deepEqual(crumbs(), [["Studio", "#/"], ["Clockwork Tide", href()], ["Rooms", href("rooms")], ["Workbench", null]]);
    assert.equal(rail().get("rooms").className, "on");
    assert.equal(rail().get("room"), undefined);
  });

  test("lists the domains in the rail by group, with their counts and problems", () => {
    open();
    assert.deepEqual(texts(view, ".rail .domains li.group"), ["Story", "Art direction", "Gameplay", "Graphics"]);
    const badges = new Map([...rail()].map(([id, a]) => [id, a.querySelector(".badge")]));
    assert.deepEqual(["characters", "places", "items", "rooms"].map((d) => badges.get(d).textContent), ["4", "5", "5", "7"]);
    assert.equal(badges.get("puzzles").className, "badge broken");
    assert.equal(badges.get("puzzles").textContent, "1");
    assert.equal(badges.get("verbs").textContent, "4");
    const last = all(view, ".rail .domains a[data-domain]").map((a) => a.dataset.domain).slice(-5);
    assert.deepEqual(last, ["puzzles", "rooms", "state", "verbs", "interface"]);   // Gameplay's, then Graphics'
    assert.equal(hrefOf(rail().get("overview")), href());
    assert.equal(rail().get("overview").className, "on");
  });

  test("lists a domain's sections in the rail, the one at the address on", () => {
    open("story", "chapters");
    const sections = all(view, ".rail .domains a[data-domain='story'] + ul a");
    assert.deepEqual(sections.map((a) => [a.querySelector("span").textContent, hrefOf(a), a.className]), [
      ["Outline", href("story", "outline"), ""], ["World", href("story", "world"), ""],
      ["Goal", href("story", "goal"), ""], ["Chapters", href("story", "chapters"), "on"]]);
    assert.equal(sections[3].querySelector(".badge").textContent, "3");
    assert.equal(rail().get("story").className, "open");
    page.go("story", []);
    assert.equal(all(view, ".rail .domains a[data-domain='story'] + ul a.on")[0].textContent, "Outline");
  });

  test("keeps the rail's sections as they are when a section's tab changes", () => {
    open("visuals", "in-game", "interface");
    const sections = () => all(view, ".rail .domains a[data-domain='visuals'] + ul a")
      .map((a) => [a.querySelector("span").textContent, hrefOf(a), a.className]);
    const listed = [["Direction", href("visuals", "direction"), ""], ["Artwork", href("visuals", "artwork"), ""],
      ["In-game", href("visuals", "in-game"), "on"]];
    assert.deepEqual(sections(), listed);
    page.go("visuals", ["in-game", "animation"]);
    assert.deepEqual(sections(), listed);
  });

  test("shows the project's problems in the status line, and the domain's above its workspace", () => {
    open("puzzles");
    assert.equal(document.querySelector("footer.status").textContent, "● 1 problem");
    assert.deepEqual(texts(view, ".workspace ul.problems li"), ["puzzles/tower.json: Wind the clock is a dead end."]);
    page.go("items", []);
    assert.equal(view.querySelector(".workspace ul.problems"), null);
  });

  test("goes where the address points as it changes, from the top of the screen", () => {
    open("puzzles");
    page.go("state", ["harbour"]);
    assert.equal(view.querySelector(".workspace .screen-head h1").textContent, "Low Tide");
    assert.equal(rail().get("state").className, "on");
  });

  test("shows the map anew when the server plays the puzzles again", () => {
    const stream = open("state", "harbour");
    const map = fixture().puzzles;
    map.chapters[1].conditions = map.chapters[1].conditions.filter((c) => c.id !== "rope");
    stream.emit("puzzles.changed", { puzzles: map });
    assert.ok(!texts(view, ".timeline-label").includes("Rope"));
  });

  test("says when there is no such project, or it is gone", () => {
    const stream = open();
    stream.emit("project.removed", {});
    assert.deepEqual(texts(view, ".workspace .notice"), ["Project folder missing"]);
    page.leave();
    page = showProject(view, "nowhere", undefined, []);
    streams.at(-1).refuse();
    assert.deepEqual(texts(view, ".workspace .notice"), ["No such project"]);
    assert.deepEqual(crumbs(), [["Studio", "#/"], ["nowhere", null]]);
  });
});

describe("the feed", () => {
  test("is empty when the page opens", () => {
    open();
    assert.deepEqual(feed(), []);
    assert.equal(view.querySelector(".feed .none").hidden, false);
  });

  test("tells each change, newest first, linking to where it shows, and points out the newest", () => {
    const stream = open();
    stream.emit("file.changed", { path: "items/net.json", file: { part: "item", data: { name: "Net" } } });
    stream.emit("file.changed", { path: "facts/winch-fixed.json", file: null });
    assert.deepEqual(feed(), [["The winch is fixed", "Fact · removed", href("state")],
      ["Net", "Item · added", href("items", "net")]]);
    assert.equal(view.querySelector(".feed .none").hidden, true);
    assert.deepEqual(all(view, ".feed .entries li").map((li) => li.classList.contains("fresh")), [true, false]);
  });

  test("tells a bench's new captures, or its problem, and shows them", () => {
    const stream = open("interface");
    const benches = structuredClone(fixture().benches);
    benches.interface.record.taken = "2026-12-18T11:00:00Z";
    stream.emit("benches.changed", { benches });
    assert.deepEqual(feed(), [["Interface", "Interface · captured 3", href("interface")]]);
    assert.ok(view.querySelector(".frame img").getAttribute("src").endsWith("?v=2026-12-18T11%3A00%3A00Z"));
    benches.interface.record = { ...benches.interface.record, taken: "2026-12-18T11:05:00Z", problem: "it broke",
      captures: [] };
    stream.emit("benches.changed", { benches: structuredClone(benches) });
    assert.deepEqual(feed()[0], ["Interface", "Interface · has a problem", href("interface")]);
    stream.emit("benches.changed", { benches: structuredClone(benches) });   // nothing new: nothing told
    assert.equal(feed().length, 2);
  });

  test("tells a file that broke, or was fixed, as that", () => {
    const stream = open();
    stream.emit("file.changed", { path: "items/rope.json", file: { part: "item", problem: "items/rope.json: no name" } });
    stream.emit("file.changed", { path: "items/rope.json", file: { part: "item", data: { name: "Rope" } } });
    assert.deepEqual(feed(), [["items/rope.json", "Items · is fixed", href("items")],
      ["items/rope.json", "Items · has a problem", href("items")]]);
  });

  test("tells what changed while the page wasn't following, once it is again", () => {
    const stream = open();
    const again = fixture();
    again.files["items/rope.json"].data.description = "Tarred.";
    stream.emit("project", again);
    assert.deepEqual(feed(), [["Rope", "Item · added description", href("items", "rope")]]);
  });

  test("points out where the change shows on the page, or its domain in the rail", () => {
    const stream = open("items");
    stream.emit("file.changed", { path: "items/rope.json", file: { part: "item", data: { name: "Rope", description: "Long." } } });
    assert.ok(view.querySelector('[data-path="items/rope.json"]').classList.contains("fresh"));
    stream.emit("file.changed", { path: "characters/osk.json", file: { part: "character", data: { name: "Osk" } } });
    assert.ok(rail().get("characters").classList.contains("fresh"));
  });
});

describe("following the agent", () => {
  const follow = (on) => {
    const box = view.querySelector(".feed .follow input");
    box.checked = on;
    box.dispatchEvent(new window.Event("change"));
  };

  test("is off at first, and a choice kept", () => {
    open();
    assert.equal(view.querySelector(".feed .follow input").checked, false);
    follow(true);
    assert.equal(localStorage.getItem("maniac.follow-the-agent"), "yes");
    page.leave();
    open();
    assert.equal(view.querySelector(".feed .follow input").checked, true);
  });

  test("goes where the newest change is", async () => {
    const stream = open();
    follow(true);
    stream.emit("file.changed", { path: "items/net.json", file: { part: "item", data: { name: "Net" } } });
    assert.equal(location.hash, href("items", "net"));
  });

  test("goes, once turned on, where the newest change was", () => {
    const stream = open();
    stream.emit("file.changed", { path: "items/net.json", file: { part: "item", data: { name: "Net" } } });
    assert.equal(location.hash, "");
    follow(true);
    assert.equal(location.hash, href("items", "net"));
  });

  test("goes nowhere when turned off", async () => {
    const stream = open();
    stream.emit("file.changed", { path: "items/net.json", file: { part: "item", data: { name: "Net" } } });
    await tick();
    assert.equal(location.hash, "");
  });
});
