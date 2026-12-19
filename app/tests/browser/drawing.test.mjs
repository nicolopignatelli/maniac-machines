// SPDX-License-Identifier: GPL-3.0-or-later
// How the app is drawn, in a real browser (tests/support/chrome.mjs): what
// elements alone can't tell, such as a frame holding what is in it, or
// controls lining up. Measured as relations between boxes, not as pixels,
// which differ between platforms and fonts.

import { after, before, describe, test } from "node:test";
import assert from "node:assert/strict";
import { browser } from "../support/chrome.mjs";
import { fixture } from "../support/fixture.mjs";

let chrome;
// A bench with many states, their names long, as a real interface's are.
function manyStates() {
  const project = fixture();
  project.project = { id: "many-states", title: "Many States" };
  const [one] = project.benches.interface.record.captures;
  project.benches.interface.record.captures = Array.from({ length: 20 }, (_, i) =>
    ({ ...one, name: `State number ${i + 1}: pointing at something with a long name` }));
  return project;
}

before(async () => { chrome = await browser({ "tide-clock": fixture(), "many-states": manyStates() }); });
after(() => chrome.close());

const PROJECT = "#/projects/tide-clock";

// The box of the panel holding `selector`, and that of the element itself.
const framed = (page, selector) => page.evaluate(`(() => {
  const inner = document.querySelector(${JSON.stringify(selector)});
  const panel = inner.closest(".panel");
  const box = (e) => { const r = e.getBoundingClientRect(); return { left: r.left, right: r.right, width: r.width }; };
  const workspace = document.querySelector(".workspace");
  return { inner: box(inner), panel: box(panel), workspace: workspace.clientWidth };
})()`);

describe("a drawing wider than the screen", () => {
  for (const [what, path, selector] of [
    ["the rooms map", `${PROJECT}/rooms`, ".map"],
    ["a room's layout", `${PROJECT}/room/bench`, "svg.layout"],
    ["a chapter's chart", `${PROJECT}/puzzles/harbour`, ".chart"],
  ]) {
    test(`stays inside its panel: ${what}`, async () => {
      const page = await chrome.open(path, { width: 640, height: 800, ready: selector });
      const { inner, panel, workspace } = await framed(page, selector);
      assert.ok(inner.width > workspace, `${what} is wider than the workspace (${inner.width} > ${workspace})`);
      assert.ok(panel.left <= inner.left && inner.right <= panel.right,
        `${what} (${inner.left}–${inner.right}) is inside its panel (${panel.left}–${panel.right})`);
      await page.close();
    });
  }
});

describe("the game's verbs", () => {
  test("their table stays inside its panel on a narrow screen, a column a chapter under its number", async () => {
    const page = await chrome.open(`${PROJECT}/verbs`, { width: 640, height: 800, ready: "table.verbs-table" });
    const { inner, panel } = await framed(page, "table.verbs-table");
    assert.ok(panel.left <= inner.left && inner.right <= panel.right,
      `the table (${inner.left}–${inner.right}) is inside its panel (${panel.left}–${panel.right})`);
    const heads = await page.boxes("table.verbs-table tr:nth-child(2) th.chapter");
    const counts = await page.boxes("table.verbs-table tr:nth-child(3) td.count");
    assert.equal(counts.length, heads.length);
    counts.forEach((cell, i) => assert.ok(Math.abs(cell.left - heads[i].left) <= 1,
      `chapter ${i + 1}'s count (${cell.left}) is under its number (${heads[i].left})`));
    const dots = await page.boxes("table.verbs-table tr:last-child .dot");   // 2, 4 and 1 puzzles
    assert.ok(dots[1].width > dots[0].width && dots[0].width > dots[2].width,
      `a dot grows with its number (${dots.map((d) => d.width).join(", ")})`);
    await page.close();
  });
});

describe("a conversation", () => {
  test("indents a choice's reply under what the player says", async () => {
    const page = await chrome.open(`${PROJECT}/conversations/bram`, { ready: "ul.choices" });
    const [said] = await page.boxes("ul.choices > li:first-child > strong");
    const [reply] = await page.boxes("ul.choices > li:first-child > ul.lines");
    assert.ok(reply.left >= said.left + 12, `the reply (${reply.left}) is indented from the choice (${said.left})`);
    assert.ok(reply.top >= said.bottom, `the reply (${reply.top}) is under the choice (${said.bottom})`);
    await page.close();
  });
});

describe("a chapter's chart", () => {
  test("draws an event dotted, apart from the puzzles", async () => {
    const page = await chrome.open(`${PROJECT}/puzzles/harbour`, { ready: ".chart .node" });
    const look = await page.evaluate(`(() => {
      const chart = document.querySelector(".chart");
      const event = document.createElement("a");
      event.className = "node event";
      chart.append(event);
      const style = (e) => { const s = getComputedStyle(e); return { border: s.borderTopStyle, fill: s.backgroundColor }; };
      return { event: style(event), puzzle: style(chart.querySelector(".node:not(.start):not(.event)")) };
    })()`);
    assert.equal(look.event.border, "dotted");
    assert.notEqual(look.event.border, look.puzzle.border);
    assert.notEqual(look.event.fill, look.puzzle.fill);
    await page.close();
  });
});

describe("the kinds of what is so", () => {
  test("an item lying around is drawn in the items' colour, outlined", async () => {
    const page = await chrome.open(`${PROJECT}/puzzles/workshop/find-key`, { ready: ".tag" });
    const look = await page.evaluate(`(() => {
      const probe = (kind) => {
        const e = document.createElement("span");
        e.className = "tag " + kind;
        document.querySelector(".workspace").append(e);
        const style = getComputedStyle(e);
        return { color: style.color, ring: style.boxShadow, fill: style.backgroundColor };
      };
      return { items: probe("items"), lying: probe("lying") };
    })()`);
    assert.equal(look.lying.color, look.items.color);
    assert.notEqual(look.lying.ring, "none");
    assert.notEqual(look.lying.fill, look.items.fill);
    await page.close();
  });
});

describe("the story spine and the moments", () => {
  test("the moments' cells stand under the spine's own", async () => {
    const page = await chrome.open(`${PROJECT}/rooms`, { ready: "nav.moments" });
    const spine = await page.boxes("nav.spine > a");
    const track = await page.boxes("nav.moments > .slot, nav.moments > .cell");
    assert.equal(track.length, spine.length);
    track.forEach((cell, i) => {
      assert.ok(Math.abs(cell.left - spine[i].left) <= 1 && Math.abs(cell.right - spine[i].right) <= 1,
        `cell ${i} (${cell.left}–${cell.right}) under the spine's (${spine[i].left}–${spine[i].right})`);
    });
    const [spineBox] = await page.boxes("nav.spine");
    const [trackBox] = await page.boxes("nav.moments");
    assert.ok(trackBox.top - spineBox.bottom >= 0 && trackBox.top - spineBox.bottom <= 12,
      `the track is right under the spine (${trackBox.top - spineBox.bottom}px apart)`);
    await page.close();
  });

  test("the spine keeps its height above a tall drawing", async () => {
    for (const path of [`${PROJECT}/rooms`, `${PROJECT}/rooms/harbour/during`, `${PROJECT}/puzzles`, `${PROJECT}/state`]) {
      const page = await chrome.open(path, { width: 900, height: 400, ready: "nav.spine" });
      const [spine] = await page.boxes("nav.spine");
      const [link] = await page.boxes("nav.spine > a");
      assert.ok(spine.height >= link.height && link.height > 20, `${path}: the spine is ${spine.height}px high`);
      await page.close();
    }
  });
});

describe("a section's tabs", () => {
  test("sit in a row under the screen's title, the one shown underlined, the panel below", async () => {
    const page = await chrome.open(`${PROJECT}/visuals/in-game/animation`, { ready: "nav.tabs" });
    const [title] = await page.boxes(".screen-head h1");
    const [nav] = await page.boxes("nav.tabs");
    const tabs = await page.boxes("nav.tabs > a");
    const [panel] = await page.boxes(".panel");
    assert.ok(tabs.every((t) => Math.abs(t.top - tabs[0].top) <= 1), "the tabs stand in one row");
    assert.ok(nav.top - title.bottom >= 12 && nav.top - title.bottom <= 20,
      `the tabs are close under the title (${nav.top - title.bottom}px)`);
    assert.ok(panel.top - nav.bottom >= 20, `the panel stands apart from the tabs (${panel.top - nav.bottom}px)`);
    const look = await page.evaluate(`(() => {
      const style = (e) => getComputedStyle(e);
      const [on, off] = [document.querySelector("nav.tabs a.on"), document.querySelector("nav.tabs a:not(.on)")];
      return { on: style(on).borderBottomColor, off: style(off).borderBottomColor, width: style(on).borderBottomWidth };
    })()`);
    assert.equal(look.width, "2px");
    assert.notEqual(look.on, look.off, "only the tab shown is underlined");
    assert.equal(look.off, "rgba(0, 0, 0, 0)");
    await page.close();
  });
});

describe("a setting", () => {
  test("lays its options in a row, only the chosen one outlined in the accent", async () => {
    const page = await chrome.open(`${PROJECT}/verb/use`, { ready: ".setting" });
    const options = await page.boxes(".setting li");
    assert.equal(options.length, 2);
    assert.ok(Math.abs(options[0].top - options[1].top) <= 1 && options[1].left > options[0].right, "side by side");
    const look = await page.evaluate(`(() => {
      const [on, off] = [document.querySelector(".setting li.on"), document.querySelector(".setting li:not(.on)")];
      return { on: getComputedStyle(on).borderColor, off: getComputedStyle(off).borderColor,
        accent: getComputedStyle(document.documentElement).getPropertyValue("--accent").trim() };
    })()`);
    assert.notEqual(look.on, look.off, "the chosen option stands out");
    assert.equal(look.on, "rgb(240, 184, 74)", `the chosen option is outlined in the accent (${look.accent})`);
    await page.close();
  });
});

describe("a bench's frame", () => {
  test("keeps the screen's proportions inside its panel, its pixels sharp, each slot over its rectangle", async () => {
    for (const width of [1400, 800]) {
      const page = await chrome.open(`${PROJECT}/interface/pointing-at-the-lamp`, { width, ready: ".frame .slot" });
      const [frame] = await page.boxes(".frame");
      const { inner, panel } = await framed(page, ".frame");
      assert.ok(panel.left <= inner.left && inner.right <= panel.right, `${width}: the frame is inside its panel`);
      assert.ok(Math.abs(frame.height - frame.width * 200 / 320) <= 1, `${width}: 320 by 200 (${frame.width}x${frame.height})`);
      const [line] = await page.boxes(".frame .slot");
      assert.ok(Math.abs(line.left - frame.left - frame.width * 98 / 320) <= 1, `${width}: the slot starts at column 98`);
      assert.ok(Math.abs(line.width - frame.width * 124 / 320) <= 1, `${width}: the slot is 124 columns wide`);
      assert.ok(Math.abs(line.top - frame.top - frame.height * 150 / 200) <= 1, `${width}: the slot starts at row 150`);
      const look = await page.evaluate(`(() => ({
        rendering: getComputedStyle(document.querySelector(".frame img")).imageRendering,
        outline: getComputedStyle(document.querySelector(".frame .slot")).outlineColor }))()`);
      assert.equal(look.rendering, "pixelated");
      assert.equal(look.outline, "rgba(0, 0, 0, 0)", "outlined only on hover");
      await page.close();
    }
  });

  test("lays many long state names out in rows, each on one line, and keeps the whole frame in sight", async () => {
    const page = await chrome.open("#/projects/many-states/interface", { width: 1400, height: 900, ready: ".frame" });
    const tabs = await page.boxes("nav.tabs > a");
    const [workspace] = await page.boxes(".workspace");
    const rows = new Set(tabs.map((t) => Math.round(t.top)));
    assert.ok(rows.size > 1, `the tabs take several rows (${rows.size})`);
    assert.ok(tabs.every((t) => t.right <= workspace.right && t.height < 40), "each tab fits, on one line");
    const [frame] = await page.boxes(".frame");
    assert.ok(frame.bottom <= workspace.bottom, `the frame (to ${frame.bottom}) shows whole (to ${workspace.bottom})`);
    assert.ok(Math.abs(frame.height - frame.width * 200 / 320) <= 1, "still 320 by 200");
    await page.close();
  });
});
