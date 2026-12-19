// SPDX-License-Identifier: GPL-3.0-or-later
// A small project, shaped as the server sends one (its project, its files
// by path with their part and data, its assets, and its puzzles' map:
// maniac.projects.model.Details, `maniac puzzles --help`), made up for
// these tests: an apprentice in a harbour town mends the town's clock.
//
// Three chapters: the workshop, where a key and the master's trust open the
// clock's case (one of its puzzles optional); the harbour, which begins by
// taking the oil can away and needs what the first chapter brought; and the
// tower, untitled, whose chart has a problem, so the map didn't play it.
// Seven rooms: the attic no chapter reaches, the lighthouse only some
// players reach, by a one-way ferry.

import { DOMAINS } from "../../src/domains.js";

const files = {
  "core.json": { part: "core", data: {
    title: "Clockwork Tide", premise: "An apprentice has one day to make the harbour's clock run again.",
    genre: "Comic adventure", tone: "Warm, salty", cover: "assets/cover.png" } },
  "story.json": { part: "story", data: {
    outline: { exposition: "Wren sweeps Osk's workshop.", climax: "The bell rings at low tide." },
    world: { description: "A harbour town that runs on one clock.", type: "Small town", rules: [
      { name: "The tide", description: "The clock sets the tide tables.", impact: "Boats wait." }] },
    goal: "Make the clock run.", conflict: "The tide won't wait." } },
  "chapters.json": { part: "chapters", data: [
    { id: "workshop", title: "The Stopped Clock", synopsis: "The clock stops; Osk blames the oil.",
      stage: "exposition", character_arc: "wren", goal: "Open the clock's case." },
    { id: "harbour", title: "Low Tide", synopsis: "Down at the quay, the winch is jammed.", stage: "rising_action",
      goal: "Ring the harbour bell." },
    { id: "tower", synopsis: "Up the bell tower." },
  ] },
  "characters/wren.json": { part: "character", data: {
    name: "Wren", role: "protagonist", description: "Osk's apprentice.", portrait: "assets/characters/wren.png",
    relationships: [{ character: "osk", relation: "Her master." }], arc: { start: "Doubts herself." } } },
  "characters/osk.json": { part: "character", data: { name: "Old Osk", role: "major", description: "The clockmaker." } },
  "characters/ferryman.json": { part: "character", data: { name: "Bram", role: "minor", description: "Runs the ferry." } },
  "characters/stranger.json": { part: "character", data: { name: "A stranger" } },
  "places/town.json": { part: "place", data: { name: "Harbour Town", description: "Roofs and gulls." } },
  "places/workshop.json": { part: "place", data: { name: "Osk's Workshop", within: "town" } },
  "places/harbour.json": { part: "place", data: { name: "The Harbour", within: "town" } },
  "places/tower.json": { part: "place", data: { name: "Bell Tower", within: "town" } },
  "places/rock.json": { part: "place", data: { name: "Seal Rock" } },
  "rooms/bench.json": { part: "room", data: {
    name: "Workbench", place: "workshop", description: "Gears everywhere.",
    exits: [{ to: "back-room", side: "back", through: "a curtain" }, { to: "quay", side: "right", through: "the shop door" }],
    layout: {
      screens: 2,
      floor: [
        { id: "floor", corners: [[0, 0.7], [1, 0.7], [1, 1], [0, 1]], size: { back: 0.6, front: 1 } },
        { id: "hatch", corners: [[0.4, 0.8], [0.5, 0.8], [0.5, 0.9], [0.4, 0.9]], closed: true, size: 0.5 },
      ],
      layers: [{ id: "bench-front", name: "The workbench", shape: [[0.1, 0.6], [0.3, 0.6], [0.3, 0.9], [0.1, 0.9]] }],
      spots: [
        { id: "curtain", name: "Curtain", area: [0.05, 0.25, 0.1, 0.5], stand: [0.1, 0.8], facing: "back", exit: "back-room" },
        { id: "oil", name: "Oil can", area: [0.25, 0.5, 0.05, 0.05], stand: [0.25, 0.8], facing: "left", item: "oil-can" },
        { id: "clock", name: "Clock", area: [0.6, 0.1, 0.1, 0.3], states: ["stopped", "ticking"], stand: [0.65, 0.8] },
        { id: "window", name: "Window", area: [0.8, 0.1, 0.15, 0.3], scenery: true },
      ],
      points: [{ id: "door", at: [0.95, 0.85] }],
    } } },
  "rooms/back-room.json": { part: "room", data: {
    name: "Back room", place: "workshop",
    exits: [{ to: "bench", side: "front", through: "a curtain" }, { to: "attic", side: "up" }] } },
  "rooms/attic.json": { part: "room", data: { name: "Attic", place: "workshop", exits: [{ to: "back-room", side: "down" }] } },
  "rooms/quay.json": { part: "room", data: {
    name: "Quay", place: "harbour",
    exits: [{ to: "bench", side: "left", through: "the shop door" }, { to: "pier", side: "front" }, { to: "loft" }] } },
  "rooms/pier.json": { part: "room", data: {
    name: "Pier", place: "harbour",
    exits: [{ to: "quay", side: "back" }, { to: "lighthouse", side: "travel", through: "the ferry", one_way: true }] } },
  "rooms/lighthouse.json": { part: "room", data: { name: "Lighthouse", place: "rock" } },
  "rooms/loft.json": { part: "room", data: { name: "Bell loft", place: "tower", exits: [{ to: "quay" }] } },
  "items/oil-can.json": { part: "item", data: { name: "Oil can", description: "Nearly empty." } },
  "items/brass-key.json": { part: "item", data: { name: "Brass key" } },
  "items/spring.json": { part: "item", data: { name: "Mainspring" } },
  "items/rope.json": { part: "item", data: { name: "Rope" } },
  "items/compass.json": { part: "item", data: { name: "Compass" } },
  "facts/osk-trusts.json": { part: "fact", data: {
    name: "Osk trusts Wren", says: "Osk believes Wren can mend the clock.", kind: "mind", about: { character: "osk" } } },
  "facts/bell-shines.json": { part: "fact", data: { name: "The bell shines", kind: "state", about: { place: "tower" } } },
  "facts/winch-fixed.json": { part: "fact", data: { name: "The winch is fixed", kind: "event" } },
  "facts/ferry-ready.json": { part: "fact", data: { name: "The ferry is ready", kind: "knowledge" } },
  "puzzles/workshop.json": { part: "puzzles", data: {
    start: { room: "bench", gives: { items: ["oil-can"], places: ["workshop"], playable: ["wren"], verbs: ["use", "open", "give"] } },
    goal: "open-case",
    puzzles: [
      { id: "find-key", name: "Find the key", needs: { places: ["workshop"] }, gives: { items: ["brass-key"] },
        obstacle: "The key is in a drawer that sticks." },
      { id: "oil-gears", name: "Oil the gears", needs: { items: ["oil-can"] }, gives: { facts: ["osk-trusts"] },
        solved_by: { verb: "use", item: "oil-can", on: { room: "bench", spot: "clock" } } },
      { id: "polish-bell", name: "Polish the bell", needs: { items: ["oil-can"] }, gives: { facts: ["bell-shines"] } },
      { id: "open-case", name: "Open the case", needs: { items: ["brass-key"], facts: ["osk-trusts"] },
        gives: { items: ["spring"], places: ["harbour"] }, takes: { items: ["brass-key"] },
        solved_by: { verb: "open", on: { room: "bench", spot: "clock" } } },
    ] } },
  "puzzles/harbour.json": { part: "puzzles", data: {
    start: { room: "quay", gives: { characters: ["ferryman"] }, takes: { items: ["oil-can"] } },
    goal: "ring-bell",
    puzzles: [
      { id: "find-rope", name: "Find a rope", needs: { places: ["harbour"] }, gives: { items: ["rope"] } },
      { id: "talk-ferryman", name: "Talk to Bram", needs: { characters: ["ferryman"] },
        gives: { facts: ["ferry-ready"], verbs: ["whistle"] } },
      { id: "fix-winch", name: "Fix the winch", needs: { items: ["spring", "rope"] }, gives: { facts: ["winch-fixed"] } },
      { id: "ring-bell", name: "Ring the bell", needs: { items: ["rope"], facts: ["winch-fixed", "ferry-ready"] },
        gives: { places: ["tower"] }, takes: { items: ["rope"] } },
    ] } },
  "puzzles/tower.json": { part: "puzzles", problem: "puzzles/tower.json: Wind the clock is a dead end.", data: {
    start: { room: "loft" },
    goal: "wind-clock",
    puzzles: [
      { id: "wind-clock", name: "Wind the clock", needs: { items: ["spring"], places: ["tower"], facts: ["bell-shines"] } },
    ] } },
  "conversations/bram.json": { part: "conversation", data: {
    name: "Bram at the ferry", characters: ["ferryman"], held: { places: ["harbour"] }, opening: "hello",
    description: "Bram won't take the ferry out until he trusts the weather.",
    nodes: [
      { id: "hello", lines: [{ by: "ferryman", text: "Ferry's shut.", first: true }],
        choices: [
          { id: "why", say: "Why is it shut?", menu: "Why?", reply: [{ by: "ferryman", text: "The winch." }], once: true, then: "winch" },
          { id: "ask-ferry", say: "Take me across.", offered: { needs: { facts: ["winch-fixed"] }, after: ["why"] }, then: "end" },
          { id: "bye", say: "Bye.", then: "end" }],
        exhausted: [{ by: "ferryman", text: "Off you go." }] },
      { id: "winch", lines: [{ by: "player", text: "I could fix it." }], choices: [{ id: "back", say: "Anyway.", then: "back" }] },
    ] } },
  "verbs.json": { part: "verbs", data: [
    { id: "use", name: "Use", preposition: "with", order: "either", description: "Do what a thing is for, or put one thing to another." },
    { id: "open", name: "Open" },
    { id: "give", name: "Give", preposition: "to", order: "as said" },
    { id: "whistle", name: "Whistle at", description: "Call the ferry, once Bram has shown how." },
  ] },
  "visuals.json": { part: "visuals", data: {
    direction: "Ink lines, washed colour.", palette: { colours: [{ name: "Brass", rgb: "#b5a642" }] },
    artwork: { rendering: "Flat washes." },
    in_game: { pictures: { rooms: "Low horizons, the floor in light." }, animation: "Few drawings, long holds.",
      interface: { verbs: "A panel under the room." } } } },
};

// A condition of the map, all its lists empty but those given.
export function condition(kind, id, fields) {
  return { kind, id, at_start: "never", at_end: "never", start_gives: false, start_takes: false,
    made_so_by: [], needed_by: [], taken_by: [], ...fields };
}

const ALWAYS = { at_start: "always", at_end: "always" };

const puzzles = { chapters: [
  { chapter: "workshop", played: true, room: "bench",
    puzzles: [
      { id: "find-key", after: [], start: true, goal: false, solved: "always" },
      { id: "oil-gears", after: [], start: true, goal: false, solved: "always" },
      { id: "polish-bell", after: [], start: true, goal: false, solved: "some" },
      { id: "open-case", after: ["find-key", "oil-gears"], start: false, goal: true, solved: "always" },
    ],
    conditions: [
      condition("items", "oil-can", { ...ALWAYS, start_gives: true, needed_by: ["oil-gears", "polish-bell"] }),
      condition("places", "workshop", { ...ALWAYS, start_gives: true, needed_by: ["find-key"] }),
      condition("items", "brass-key", { made_so_by: ["find-key"], needed_by: ["open-case"], taken_by: ["open-case"] }),
      condition("facts", "osk-trusts", { at_end: "always", made_so_by: ["oil-gears"], needed_by: ["open-case"] }),
      condition("facts", "bell-shines", { at_end: "some", made_so_by: ["polish-bell"] }),
      condition("items", "spring", { at_end: "always", made_so_by: ["open-case"] }),
      condition("places", "harbour", { at_end: "always", made_so_by: ["open-case"] }),
      condition("verbs", "use", { ...ALWAYS, needed_by: ["oil-gears"] }),
      condition("verbs", "open", { ...ALWAYS, needed_by: ["open-case"] }),
      condition("verbs", "give", ALWAYS),
    ],
    rooms: [
      { id: "bench", at_start: "always", during: "always", at_end: "always" },
      { id: "back-room", at_start: "always", during: "always", at_end: "always" },
      { id: "attic", at_start: "never", during: "never", at_end: "never" },
      { id: "quay", at_start: "never", during: "always", at_end: "always" },
      { id: "pier", at_start: "never", during: "always", at_end: "always" },
      { id: "loft", at_start: "never", during: "never", at_end: "never" },
      { id: "lighthouse", at_start: "never", during: "never", at_end: "never" },
    ] },
  { chapter: "harbour", played: true, room: "quay",
    puzzles: [
      { id: "find-rope", after: [], start: false, goal: false, solved: "always" },
      { id: "talk-ferryman", after: [], start: true, goal: false, solved: "always" },
      { id: "fix-winch", after: ["find-rope"], start: false, goal: false, solved: "always" },
      { id: "ring-bell", after: ["find-rope", "fix-winch", "talk-ferryman"], start: false, goal: true, solved: "always" },
    ],
    conditions: [
      condition("items", "oil-can", { start_takes: true }),
      condition("items", "spring", { ...ALWAYS, needed_by: ["fix-winch"] }),
      condition("places", "harbour", { ...ALWAYS, needed_by: ["find-rope"] }),
      condition("characters", "ferryman", { ...ALWAYS, start_gives: true, needed_by: ["talk-ferryman"] }),
      condition("items", "rope", { made_so_by: ["find-rope"], needed_by: ["fix-winch", "ring-bell"], taken_by: ["ring-bell"] }),
      condition("facts", "winch-fixed", { at_end: "always", made_so_by: ["fix-winch"], needed_by: ["ring-bell"] }),
      condition("facts", "ferry-ready", { at_end: "always", made_so_by: ["talk-ferryman"], needed_by: ["ring-bell"] }),
      condition("places", "tower", { at_end: "always", made_so_by: ["ring-bell"] }),
      condition("facts", "osk-trusts", ALWAYS),
      condition("facts", "bell-shines", { at_start: "some", at_end: "some" }),
      condition("places", "workshop", ALWAYS),
      condition("verbs", "use", ALWAYS),
      condition("verbs", "open", ALWAYS),
      condition("verbs", "give", ALWAYS),
      condition("verbs", "whistle", { at_end: "always", made_so_by: ["talk-ferryman"] }),
    ],
    rooms: [
      { id: "bench", at_start: "always", during: "always", at_end: "always" },
      { id: "back-room", at_start: "always", during: "always", at_end: "always" },
      { id: "attic", at_start: "never", during: "never", at_end: "never" },
      { id: "quay", at_start: "always", during: "always", at_end: "always" },
      { id: "pier", at_start: "always", during: "always", at_end: "always" },
      { id: "loft", at_start: "never", during: "always", at_end: "always" },
      { id: "lighthouse", at_start: "never", during: "some", at_end: "some" },
    ] },
  { chapter: "tower", played: false, room: "loft",
    puzzles: [{ id: "wind-clock", after: [], start: false, goal: true, solved: null }],
    conditions: [
      condition("items", "spring", { at_start: "always", at_end: null, needed_by: ["wind-clock"] }),
      condition("places", "tower", { at_start: "always", at_end: null, needed_by: ["wind-clock"] }),
      condition("facts", "bell-shines", { at_start: "some", at_end: null, needed_by: ["wind-clock"] }),
    ],
    rooms: [] },
] };

const assets = { "assets/cover.png": "1", "assets/characters/wren.png": "3" };

// The project, fresh for each test to change as it needs.
// The project's benches (maniac.benches): its interface's, run once.
const slot = (symbol, name, rect, fields = {}) => ({ symbol, id: 2, slot: 3, name, mode: "visible", rect, image: false,
  object: 0, pointed: false, highlighted: false, color: 7, hicolor: 15, dimcolor: 8, bkcolor: 0, charset: 1, center: false, ...fields });
const benches = {
  interface: { aspect: "interface", subject: null, outdated: false, record: {
    bench: "interface", aspect: "interface", subject: null, taken: "2026-12-18T10:30:00Z", problem: null,
    captures: [
      { type: "state", name: "Idle", image: "state-idle.png", screen: { w: 320, h: 200, main_top: 0, main_h: 144 },
        slots: [slot("Line", "Walk to", [133, 150, 54, 8], { center: true, color: 14 }),
          slot("LookAt", "Look at", [8, 184, 54, 8])] },
      { type: "state", name: "Pointing at the lamp", image: "state-pointing-at-the-lamp.png",
        screen: { w: 320, h: 200, main_top: 0, main_h: 144 },
        slots: [slot("Line", "Walk to the lamp", [98, 150, 124, 9], { center: true, color: 14 }),
          slot("LookAt", "Look at", [8, 184, 54, 8], { color: 11 })] },
      { type: "state", name: "Pointing at Look at", image: "state-pointing-at-look-at.png",
        screen: { w: 320, h: 200, main_top: 0, main_h: 144 },
        slots: [slot("Line", "Look at", [133, 150, 54, 8], { center: true, color: 14 }),
          slot("LookAt", "Look at", [8, 184, 54, 8], { pointed: true, highlighted: true })] },
    ] } },
};

export function fixture() {
  return structuredClone({ project: { id: "tide-clock", title: "Clockwork Tide" }, files, assets, puzzles, benches });
}

// A project with nothing in it yet.
export function empty() {
  return { project: { id: "blank", title: null }, files: {}, assets: {}, puzzles: { chapters: [] }, benches: {} };
}

// The addresses of a project's pages, as project.js makes them.
export function hrefs(id) {
  const base = `#/projects/${encodeURIComponent(id)}`;
  return (domain, ...parts) => [base, domain, ...parts].filter(Boolean)
    .map((p, i) => (i ? encodeURIComponent(p) : p)).join("/");
}

export function domain(id) {
  return DOMAINS.find((d) => d.id === id);
}

// What a domain shows of `project` at `at` (an address's parts after the
// domain's), as project.js asks it: {workspace, crumbs, root}, the root
// holding the workspace's elements, to query.
export function show(project, id, ...at) {
  const { files, assets } = project;
  const asset = (path) => (path in assets ? `/api/projects/${project.project.id}/${path}?v=${assets[path]}` : null);
  const assetFiles = (path) => (path in assets ? [path] : Object.keys(assets).filter((p) => p.startsWith(`${path}/`)).sort());
  const capture = (name, file) => `/api/projects/${project.project.id}/captures/${name}/${file}`
    + `?v=${project.benches?.[name]?.record?.taken ?? ""}`;
  const shown = domain(id).show({ project: project.project, files, puzzles: project.puzzles, benches: project.benches ?? {},
    at, href: hrefs(project.project.id), asset, assetFiles, capture });
  const root = document.createElement("div");
  root.append(...shown.workspace);
  return { ...shown, root };
}

// What the feed says of a file's change (a domain's changes()).
export function changes(project, id, path, before, after) {
  return domain(id).changes({ path, before, after, files: project.files, href: hrefs(project.project.id) });
}

// Helpers to read what is shown.
export const all = (root, selector) => [...root.querySelectorAll(selector)];
export const texts = (root, selector) => all(root, selector).map((e) => e.textContent.trim());
export const hrefOf = (e) => e?.getAttribute("href");
export const notices = (root) => texts(root, ".notice");
export const tipOf = (e) => JSON.parse(e.dataset.tip);
