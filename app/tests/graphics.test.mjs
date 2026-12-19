// SPDX-License-Identifier: GPL-3.0-or-later
// Graphics (domains.js): a bench's captures as the engine drew them, the
// interface's first: its states in tabs, each frame with its slots outlined.

import { describe, test } from "node:test";
import assert from "node:assert/strict";
import { all, empty, fixture, hrefOf, hrefs, notices, show, texts, tipOf } from "./support/fixture.mjs";

const href = hrefs("tide-clock");

describe("the interface", () => {
  test("shows its captured states in tabs, the first at the domain's address", () => {
    const { root, crumbs } = show(fixture(), "interface");
    assert.deepEqual(crumbs, [["Idle"]]);
    assert.deepEqual(all(root, ".tabs a").map((a) => [a.textContent, hrefOf(a), a.className]), [
      ["Idle", href("interface", "idle"), "on"],
      ["Pointing at the lamp", href("interface", "pointing-at-the-lamp"), ""],
      ["Pointing at Look at", href("interface", "pointing-at-look-at"), ""]]);
    const img = root.querySelector(".frame img");
    assert.equal(img.getAttribute("src"), "/api/projects/tide-clock/captures/interface/state-idle.png?v=2026-12-18T10:30:00Z");
    assert.equal(img.getAttribute("alt"), "Idle");
  });

  test("outlines each slot in the frame's proportions, with what the engine says of it", () => {
    const { root } = show(fixture(), "interface", "pointing-at-the-lamp");
    const slots = all(root, ".frame .slot");
    assert.equal(slots.length, 2);
    assert.equal(slots[0].style.left, `${(98 / 320) * 100}%`);
    assert.equal(slots[0].style.width, `${(124 / 320) * 100}%`);
    assert.equal(slots[0].style.top, `${(150 / 200) * 100}%`);
    assert.deepEqual(tipOf(slots[0]), { title: "Walk to the lamp", rows: [["Slot", ["Line"]], ["Position", ["98, 150"]],
      ["Size", ["124 × 9"]], ["State", ["Visible"]], ["Colours", ["14 · 15 · 8"]]] });
    assert.equal(slots[1].className, "slot");
    assert.deepEqual(tipOf(slots[1]).rows[3], ["State", ["Visible"]]);   // proposed, in its colour, not pointed at
  });

  test("marks the slot the pointer is on", () => {
    const slots = all(show(fixture(), "interface", "pointing-at-look-at").root, ".frame .slot");
    assert.deepEqual(slots.map((s) => s.className), ["slot", "slot pointed"]);
    assert.deepEqual(tipOf(slots[1]).rows[3], ["State", ["Pointed"]]);
  });

  test("says when it was built and whether that is outdated, and offers no run", () => {
    const project = fixture();
    const shown = show(project, "interface");
    assert.match(texts(shown.root, ".bench-meta")[0], /^Built \d\d:\d\d$/);
    assert.deepEqual(texts(shown.root, ".bench-meta .outdated"), []);
    assert.equal(shown.root.querySelector("button"), null);
    project.benches.interface.outdated = true;
    assert.deepEqual(texts(show(project, "interface").root, ".bench-meta .outdated"), ["Outdated"]);
  });

  test("shows a run's problem, and what is missing", () => {
    const project = fixture();
    project.benches.interface.record.problem = "the bench doesn't build: no .scc files";
    project.benches.interface.record.captures = [];
    const { root } = show(project, "interface");
    assert.deepEqual(texts(root, ".problems li"), ["the bench doesn't build: no .scc files"]);
    assert.equal(root.querySelector(".tabs"), null);
    assert.deepEqual(texts(show(empty(), "interface").root, ".none"), ["None"]);
    assert.deepEqual(notices(show(fixture(), "interface", "scene").root), ["No state scene"]);
    const never = fixture();
    never.benches.interface.record = null;
    assert.deepEqual(texts(show(never, "interface").root, ".bench-meta"), ["Never run"]);
  });
});
