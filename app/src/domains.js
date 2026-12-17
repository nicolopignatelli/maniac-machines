// SPDX-License-Identifier: GPL-3.0-or-later
// A project's domains, as the rail lists them: each shows the files of its
// parts (server/home/schemas/) in the workspace, and each thing in them
// (a chapter, a character) on a screen of its own.
//
// A domain is {id, name, group?, hidden?, under?, parts, count?(files), sections?,
// show(context), changes?(change)}: the group the rail lists it in (GROUPS);
// hidden if the rail doesn't list it (a screen reached by its links), and
// then under the domain it is part of, which the rail and the trail show. Its sections, if it has them, are what the rail
// lists under it, [{id, name, count?(files), sections?}], nested as deep as it needs: the
// address of one is its id after its parents', and a part the address
// lacks picks the first of its level. The context is
// {project, files, puzzles, at, href(domain, ...parts), asset(path), assetFiles(path)},
// `puzzles` being the puzzles' map as the server plays them (maniac.projects.puzzles), `at`
// being where in the domain the address points (its parts after the
// domain's: a section, a thing...), and show returns {workspace: [elements],
// crumbs?: [[text, href?], ...]}, the crumbs after the
// domain's; asset gives the address of one of the project's assets, or
// null if it isn't there, and assetFiles the files an asset holds (itself,
// or those of its folder). Elements showing a file carry its path in data-path, so a change
// can point them out.
//
// A change is {path, before, after, files, href}: a file's content before and
// after (undefined when it isn't there), and changes returns what the feed
// says of it: [{subject, section, detail?, href}], one entry per thing that
// changed: the thing (a character's name, a section) and where it is (Character,
// Story).

import { element, link } from "./dom.js";
import { rendered, renderedLine } from "./markdown.js";

// The files of a part, by path: [[path, file]].
function ofPart(files, part) {
  return Object.entries(files)
    .filter(([, file]) => file.part === part && file.data)
    .sort(([a], [b]) => a.localeCompare(b));
}

function data(files, path) {
  return files[path]?.data ?? {};
}

function shows(path, e) {
  e.dataset.path = path;
  return e;
}

// A labelled piece of a panel: its label and what is under it, or `none`
// in the muted face when there is nothing.
function field(label, content, none) {
  const div = element("div", null, "field");
  div.append(element("h4", label), content ?? element("p", none, "none"));
  return div;
}

function text(markdown) {
  return markdown ? rendered(markdown) : null;
}

// A one-line text (a description) as a paragraph.
function line(markdown) {
  if (!markdown) return null;
  const p = element("p");
  p.append(renderedLine(markdown));
  return p;
}

// A panel of the workspace, with its heading and a link to where it comes
// from in full. A section that is one panel has no heading: its screen's
// title names it.
function panel(heading, more, ...content) {
  const section = element("section", null, "panel");
  if (heading) {
    const h3 = element("h3", heading);
    if (more) h3.append(more);
    section.append(h3);
  }
  section.append(...content);
  return section;
}

// A picture in the project: its image, or what stands in for it: `none`
// when there is none yet, its path when it isn't one of the project's
// assets. It carries its path in data-asset, so a change can point it out.
// Its shape, if its schema fixes one, frames it: "upright" (3:4), "wide"
// (16:9) or "square" (1:1).
function picture(path, none, asset, shape) {
  const src = path ? asset(path) : null;
  const figure = element("figure", null, ["picture", src ? null : "missing", shape].filter(Boolean).join(" "));
  if (src) {
    const img = element("img");
    img.src = src;
    img.alt = "";
    figure.append(img);
    figure.dataset.asset = path;
  } else figure.append(path ? element("code", path) : element("span", none));
  return figure;
}

// A card's or the cast's small picture: the image, or the stripes when there is none.
// Its shape, if given, frames it whole: "upright" (3:4).
function thumb(path, asset, shape) {
  const src = path ? asset(path) : null;
  if (!src) return element("i", null, ["portrait", shape].filter(Boolean).join(" "));
  const img = element("img", null, ["thumb", shape].filter(Boolean).join(" "));
  img.src = src;
  img.alt = "";
  img.dataset.asset = path;
  return img;
}

// Pictures in a grid, each with its caption if it has one: [[path, caption?]].
function gallery(shown, asset) {
  const ul = element("ul", null, "gallery");
  for (const [path, caption] of shown) {
    const li = element("li");
    const figure = picture(path, null, asset);
    if (caption) figure.append(element("figcaption", caption));
    li.append(figure);
    ul.append(li);
  }
  return ul;
}

// What changed between two versions of an object, field by field, named by
// `labels` (fields without a label are left out): "added exposition, climax ·
// changed goal · removed time", or null if none of them changed.
function changed(before, after, labels) {
  const verbs = { added: [], changed: [], removed: [] };
  for (const [key, label] of Object.entries(labels)) {
    const [a, b] = [before?.[key], after?.[key]];
    if (JSON.stringify(a) === JSON.stringify(b)) continue;
    verbs[a === undefined ? "added" : b === undefined ? "removed" : "changed"].push(label);
  }
  const parts = Object.entries(verbs).filter(([, labels]) => labels.length)
    .map(([verb, labels]) => `${verb} ${labels.join(", ")}`);
  return parts.length ? parts.join(" · ") : null;
}

// The characters' roles, in the order they are shown (character.schema.json),
// and the characters by role, then by name: protagonists first, then major
// characters, then minor ones, then those without a role yet.
const ROLES = { protagonist: "Protagonists", major: "Major characters", minor: "Minor characters" };
const ROLE_NAMES = { protagonist: "Protagonist", major: "Major", minor: "Minor" };

function byRole(characters) {
  const rank = (file) => {
    const i = Object.keys(ROLES).indexOf(file.data.role);
    return i < 0 ? Object.keys(ROLES).length : i;
  };
  return [...characters].sort(([a, x], [b, y]) => rank(x) - rank(y) || a.localeCompare(b));
}

// The characters' ids are their files' names: characters/ID.json.
function characterId(path) {
  return path.replace(/^characters\//, "").replace(/\.json$/, "");
}

const overview = {
  id: "overview",
  name: "Overview",
  parts: ["core"],
  show({ project, files, href, asset }) {
    const core = data(files, "core.json");
    const story = data(files, "story.json");
    const characters = byRole(ofPart(files, "character"));

    const hero = shows("core.json", element("section", null, "hero"));
    const about = element("div", null, "about");
    const title = element("h1", core.title ?? project.id, core.title ? "title" : "title untitled");
    if (!core.title) title.append(element("small", "no title yet"));
    const feel = element("div", null, "pair");
    feel.append(field("Genre", text(core.genre), "No genre yet."), field("Tone", text(core.tone), "No tone yet."));
    about.append(title, field("Premise", text(core.premise), "No premise yet."), feel);
    hero.append(picture(core.cover, "No cover yet", asset, "upright"), about);

    const world = shows("story.json", panel("World", link(href("story", "world"), "Story →"),
      text(story.world?.description) ?? element("p", "No world yet.", "none")));
    const goal = shows("story.json", panel("Goal", link(href("story", "goal"), "Story →"),
      text(story.goal) ?? element("p", "No goal yet.", "none")));
    const cast = element("ul", null, "cast");
    for (const [path, file] of characters) {
      const li = shows(path, element("li"));
      li.append(link(href("characters", characterId(path)), thumb(file.data.portrait, asset), element("span", file.data.name)));
      cast.append(li);
    }
    const castPanel = panel("Cast", link(href("characters"), "Characters →"),
      characters.length ? cast : element("p", "No characters yet.", "none"));

    const column = element("div", null, "column");
    column.append(world, goal);
    const glimpses = element("div", null, "glimpses");
    glimpses.append(column, castPanel);
    return { workspace: [hero, glimpses] };
  },
  changes({ before, after, href }) {
    const detail = changed(before, after,
      { title: "title", premise: "premise", genre: "genre", tone: "tone", cover: "cover" });
    return detail ? [{ subject: "Core", section: "Overview", detail, href: href() }] : [];
  },
};

// The stages of the story's outline, in order, as chapters name them too.
const STAGES = {
  exposition: "Exposition",
  inciting_event: "Inciting event",
  rising_action: "Rising action",
  dilemma: "Dilemma",
  climax: "Climax",
  denouement: "Denouement",
};

// The character arc a chapter advances, if it does: its character's, linked to them.
function arc(chapter, files, href) {
  const id = chapter.character_arc;
  if (!id) return null;
  return link(href("characters", id), `${data(files, `characters/${id}.json`).name ?? id}'s arc`);
}

function outlineSection(story) {
  const stages = element("div", null, "stages");
  stages.append(...Object.entries(STAGES).map(([key, label]) =>
    field(label, text(story.outline?.[key]), `No ${label.toLowerCase()} yet.`)));
  return [shows("story.json", panel(null, null, stages))];
}

function worldSection(story, asset) {
  const world = story.world ?? {};
  const beside = element("div", null, "beside");
  const about = element("div");
  const kind = element("div", null, "pair");
  kind.append(field("Type", text(world.type), "No type yet."), field("Time", text(world.time), "No time yet."));
  about.append(field("Description", text(world.description), "No description yet."), kind,
    field("Society", text(world.society), "No society yet."));
  beside.append(about, picture(world.image, "No picture yet", asset, "wide"));

  const rules = element("ul", null, "named");
  for (const rule of world.rules ?? []) {
    const li = element("li");
    li.append(element("strong", rule.name), text(rule.description) ?? element("p", "No description yet.", "none"),
      field("Impact", text(rule.impact), "No impact yet."));
    rules.append(li);
  }
  return [shows("story.json", panel(null, null, beside,
    field("Rules", rules.children.length ? rules : null, "No rules yet.")))];
}

function goalSection(story) {
  const stakes = element("div", null, "pair");
  stakes.append(field("Goal", text(story.goal), "No goal yet."),
    field("Conflict", text(story.conflict), "No conflict yet."));
  return [shows("story.json", panel(null, null, stakes))];
}

// A thing's own screen: what it is (a chapter's number, say), its title,
// and what it holds.
function screenHead(overline, title, untitled) {
  const head = element("header", null, "screen-head");
  if (overline) head.append(element("p", overline, "overline"));
  head.append(element("h1", title, untitled ? "untitled" : null));
  return head;
}

function chaptersSection(chapters, files, href, asset) {
  const list = element("ol", null, "chapters");
  for (const chapter of chapters) {
    const li = element("li");
    const head = element("div", null, "chapter-head");
    const open = link(href("story", "chapters", chapter.id),
      element("strong", chapter.title ?? chapter.id, chapter.title ? null : "untitled"));
    head.append(open);
    // The whole row opens the chapter, as its title does, but for the links in it (an arc's).
    li.addEventListener("click", (event) => {
      if (!event.target.closest("a") && !window.getSelection().toString()) location.hash = open.hash;
    });
    const advances = arc(chapter, files, href);   // the arc it advances, if it does
    if (advances) {
      const where = element("span", null, "where");
      where.append(advances);
      head.append(where);
    }
    li.append(head, text(chapter.synopsis) ?? element("p", "No synopsis yet.", "none"),
      picture(chapter.picture, "No picture yet", asset, "wide"));
    list.append(li);
  }
  return [shows("chapters.json", panel(null, null,
    chapters.length ? list : element("p", "No chapters yet.", "none")))];
}

// A chapter's screen: its synopsis to be read, beside its picture and what
// frames it, and the chapters before and after it.
function chapterScreen(chapters, i, files, href, asset) {
  const chapter = chapters[i];
  const name = (c) => `${chapters.indexOf(c) + 1}. ${c.title ?? c.id}`;
  const reading = element("div", null, "reading");
  const frame = shows("chapters.json", panel(null, null,
    field("Stage", chapter.stage ? element("p", STAGES[chapter.stage]) : null, "No stage yet."),
    field("Character arc", arc(chapter, files, href), "No character arc."),
    field("Start", text(chapter.start), "No start yet."),
    field("Goal", text(chapter.goal), "No goal yet."),
    field("End", text(chapter.end), "No end yet."),
    field("In gameplay", link(href("puzzles", chapter.id), "Its puzzles →"), "")));
  const aside = element("div", null, "column");   // its picture, above what frames it
  aside.append(shows("chapters.json", picture(chapter.picture, "No picture yet", asset, "wide")), frame);
  reading.append(shows("chapters.json", panel("Synopsis", null,
    text(chapter.synopsis) ?? element("p", "No synopsis yet.", "none"))), aside);
  const turn = element("nav", null, "turn");
  const [before, after] = [chapters[i - 1], chapters[i + 1]];
  turn.append(before ? link(href("story", "chapters", before.id), `← ${name(before)}`) : element("span"),
    after ? link(href("story", "chapters", after.id), `${name(after)} →`) : element("span"));
  return [screenHead(`Chapter ${i + 1}`, chapter.title ?? chapter.id, !chapter.title), reading, turn];
}

function chaptersOf(files) {
  return Array.isArray(files["chapters.json"]?.data) ? files["chapters.json"].data : [];
}

// The story: its foundation (story.json) in three sections, its chapters
// (chapters.json) in a fourth, each chapter on a screen of its own:
// #/projects/ID/story[/SECTION[/CHAPTER]].
const story = {
  id: "story",
  name: "Plot",
  group: "story",
  parts: ["story", "chapters"],
  sections: [
    { id: "outline", name: "Outline" },
    { id: "world", name: "World" },
    { id: "goal", name: "Goal" },
    { id: "chapters", name: "Chapters", count: (files) => chaptersOf(files).length },
  ],
  show({ files, at, href, asset }) {
    const story = data(files, "story.json");
    const chapters = chaptersOf(files);
    const [section = "outline"] = at;
    const name = this.sections.find((s) => s.id === section)?.name;
    if (!name) return { workspace: [element("p", `There is no section ${section}.`, "notice")] };
    const head = screenHead(null, name);

    if (section === "outline") return { workspace: [head, ...outlineSection(story)], crumbs: [[name]] };
    if (section === "world") return { workspace: [head, ...worldSection(story, asset)], crumbs: [[name]] };
    if (section === "goal") return { workspace: [head, ...goalSection(story)], crumbs: [[name]] };

    if (!at[1]) return { workspace: [head, ...chaptersSection(chapters, files, href, asset)], crumbs: [[name]] };
    const crumbs = [[name, href("story", "chapters")]];
    const i = chapters.findIndex((c) => c.id === at[1]);
    if (i < 0) {
      return { workspace: [head, element("p", `There is no chapter ${at[1]}.`, "notice"),
        ...chaptersSection(chapters, files, href, asset)], crumbs };
    }
    const chapter = chapters[i];
    return { workspace: chapterScreen(chapters, i, files, href, asset), crumbs: [...crumbs, [chapter.title ?? chapter.id]] };
  },
  changes({ path, before, after, href }) {
    if (path === "chapters.json") return chapterChanges(before, after, href);
    const stages = Object.fromEntries(Object.entries(STAGES).map(([key, label]) => [key, label.toLowerCase()]));
    return [
      ["Outline", "outline", changed(before?.outline, after?.outline, stages)],
      ["World", "world", changed(before?.world, after?.world, { description: "description", image: "picture",
        type: "type", time: "time", society: "society", rules: "rules" })],
      ["Goal", "goal", changed(before, after, { goal: "goal", conflict: "conflict" })],
    ].filter(([, , detail]) => detail).map(([name, id, detail]) => ({ subject: name, section: "Plot", detail, href: href("story", id) }));
  },
};

// The chapters' changes: one entry per chapter added, removed or changed
// (which of its fields), by id, and one if those that stayed changed order.
function chapterChanges(before, after, href) {
  const list = (chapters) => (Array.isArray(chapters) ? chapters : []);
  const old = new Map(list(before).map((c) => [c.id, c]));
  const now = new Map(list(after).map((c) => [c.id, c]));
  const name = (c) => ({ subject: c.title ?? c.id, section: "Chapter" });
  const entries = [];
  for (const [id, chapter] of now) {
    const at = href("story", "chapters", id);
    const detail = old.has(id) ? changed(old.get(id), chapter,
      { title: "title", synopsis: "synopsis", start: "start", goal: "goal", end: "end", stage: "stage", character_arc: "character arc", picture: "picture" })
      : "added";
    if (detail) entries.push({ ...name(chapter), detail, href: at });
  }
  for (const [id, chapter] of old) {
    if (!now.has(id)) entries.push({ ...name(chapter), detail: "removed", href: href("story", "chapters") });
  }
  const stayed = (chapters) => [...chapters.keys()].filter((id) => old.has(id) && now.has(id)).join("/");
  if (stayed(old) !== stayed(now)) entries.push({ subject: "Chapters", section: "Plot", detail: "reordered", href: href("story", "chapters") });
  return entries;
}

// The groups of a character's sheet, in the order they are shown, each
// with its fields (character.schema.json): [key, name, [[field, name]...]].
const SHEET = [
  ["identity", "Identity", [["full_name", "Full name"], ["other_names", "Other names"], ["pronouns", "Pronouns"],
    ["age", "Age"], ["origin", "Origin"], ["occupation", "Occupation"]]],
  ["appearance", "Appearance", [["build", "Build"], ["look", "Look"], ["clothing", "Clothing"], ["features", "Features"]]],
  ["personality", "Personality", [["traits", "Traits"], ["values", "Values"], ["contradictions", "Contradictions"]]],
  ["inner_life", "Inner life", [["want", "Want"], ["need", "Need"], ["fear", "Fear"], ["wound", "Wound"],
    ["false_belief", "False belief"], ["secrets", "Secrets"], ["worldview", "Worldview"]]],
  ["background", "Background", [["family", "Family"], ["formative_events", "Formative events"], ["past", "Past"]]],
  ["abilities", "Abilities", [["strengths", "Strengths"], ["weaknesses", "Weaknesses"]]],
];

// The pictures of a character study, in the order they are shown, beside its details.
const STUDY = [["turnaround", "Turnaround"], ["expressions", "Expressions"], ["poses", "Poses"], ["colours", "Colours"]];

// Fields two by two, the last alone if they are odd.
function pairs(fields) {
  const out = [];
  for (let i = 0; i < fields.length; i += 2) {
    const pair = element("div", null, "pair");
    pair.append(fields[i], fields[i + 1] ?? element("div"));
    out.push(pair);
  }
  return out;
}

// A list of links to characters, each with what is said of them: [[id, text]].
function characterLinks(list, files, href) {
  const ul = element("ul", null, "relations");
  for (const [id, said] of list) {
    const li = element("li");
    li.append(link(href("characters", id), data(files, `characters/${id}.json`).name ?? id));
    const text = line(said);
    if (text) li.append(text);
    ul.append(li);
  }
  return ul;
}

// A character's screen: who they are, beside their portrait; their sheet,
// group by group; how they stand with the others, and the others with them;
// their arc, with the chapters that advance it; and their study.
function characterScreen([path, { data: character }], files, href, asset, assetFiles) {
  const id = characterId(path);
  const beside = element("div", null, "beside");
  const about = element("div");
  about.append(field("Role", character.role ? element("p", ROLE_NAMES[character.role]) : null, "No role yet."),
    field("Description", line(character.description), "No description yet."),
    field("Voice", text(character.voice), "No voice yet."));
  beside.append(about, picture(character.portrait, "No portrait yet", asset, "upright"));

  const sheet = SHEET.map(([key, name, fields]) => {
    const group = character[key] ?? {};
    const content = fields.some(([f]) => group[f])
      ? pairs(fields.map(([f, n]) => field(n, text(group[f]), `No ${n.toLowerCase()} yet.`)))
      : [element("p", `No ${name.toLowerCase()} yet.`, "none")];
    return shows(path, panel(name, null, ...content));
  });

  const theirs = (character.relationships ?? []).map(({ character: other, relation }) => [other, relation]);
  const others = ofPart(files, "character").flatMap(([p, file]) => (file.data.relationships ?? [])
    .filter((r) => r.character === id).map((r) => [characterId(p), r.relation]));
  const relationships = element("div", null, "pair");
  relationships.append(
    field(`${character.name} with the others`, theirs.length ? characterLinks(theirs, files, href) : null,
      "No relationships yet."),
    field(`The others with ${character.name}`, others.length ? characterLinks(others, files, href) : null,
      "None with them yet."));

  const chapters = Array.isArray(files["chapters.json"]?.data) ? files["chapters.json"].data : [];
  const advancing = element("ul", null, "links");
  chapters.forEach((chapter, i) => {
    if (chapter.character_arc !== id) return;
    const li = element("li");
    li.append(link(href("story", "chapters", chapter.id), `${i + 1}. ${chapter.title ?? chapter.id}`));
    advancing.append(li);
  });
  const arc = character.arc ?? {};
  const ends = element("div", null, "pair");
  ends.append(field("Start", text(arc.start), "No start yet."), field("End", text(arc.end), "No end yet."));

  const study = character.study ?? {};
  const sheetOf = (shown) => {
    if (!shown) return null;
    const held = assetFiles(shown);
    return held.length ? gallery(held.map((p) => [p]), asset) : picture(shown, null, asset);
  };
  const details = (study.details ?? []).map(({ picture: shown, caption }) => [shown, caption]);
  const studied = STUDY.map(([key, name]) => field(name, sheetOf(study[key]), `No ${name.toLowerCase()} yet.`));
  studied.push(field("Details", details.length ? gallery(details, asset) : null, "No details yet."));

  return {
    workspace: [screenHead("Character", character.name), shows(path, panel(null, null, beside)), ...sheet,
      shows(path, panel("Relationships", null, relationships)),
      shows(path, panel("Arc", null, ends,
        field("Chapters that advance it", advancing.children.length ? advancing : null, "No chapter advances it yet."))),
      shows(path, panel("Study", null, ...studied)), shows(path, usedIn(files, "characters", id, href)),
      talksOf(files, id, href), shows(path, factsAbout(files, "character", id, href))],
    crumbs: [[character.name]],
  };
}

const characters = {
  id: "characters",
  name: "Characters",
  group: "story",
  parts: ["character"],
  count: (files) => ofPart(files, "character").length,
  show({ files, at, href, asset, assetFiles }) {
    const [item] = at;
    const all = byRole(ofPart(files, "character"));
    // One group per role, in order, each a grid of cards; those without a role yet last.
    const groups = [...Object.entries(ROLES), [undefined, "No role yet"]].map(([role, name]) => {
      const members = all.filter(([, file]) => file.data.role === role);
      if (!members.length) return null;
      const grid = element("ul", null, "cards");
      for (const [path, file] of members) {
        const li = shows(path, element("li", null, "card"));
        const body = element("div", null, "card-text");
        body.append(element("strong", file.data.name));
        const description = line(file.data.description);
        if (description) body.append(description);
        li.append(link(href("characters", characterId(path)), thumb(file.data.portrait, asset, "upright"), body));
        grid.append(li);
      }
      const group = element("section", null, "group");
      group.append(element("h3", name), grid);
      return group;
    }).filter(Boolean);
    const list = all.length ? groups : [element("p", "No characters yet.", "none")];
    if (!item) return { workspace: list };

    const found = all.find(([path]) => characterId(path) === item);
    if (!found) return { workspace: [element("p", `There is no character ${item}.`, "notice"), ...list] };
    return characterScreen(found, files, href, asset, assetFiles);
  },
  changes({ path, before, after, href }) {
    const id = characterId(path);
    const name = (after ?? before)?.name ?? id;
    const entry = { subject: name, section: "Character" };
    if (!before) return [{ ...entry, detail: "added", href: href("characters", id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("characters") }];
    const detail = changed(before, after, { name: "name", description: "description", role: "role",
      identity: "identity", appearance: "appearance", voice: "voice", personality: "personality",
      inner_life: "inner life", background: "background", abilities: "abilities", relationships: "relationships",
      arc: "arc", portrait: "portrait", study: "study" });
    return detail ? [{ ...entry, detail, href: href("characters", id) }] : [];
  },
};

function placeId(path) {
  return path.replace(/^places\//, "").replace(/\.json$/, "");
}

// The places by id, each with its path and content.
function placesOf(files) {
  return new Map(ofPart(files, "place").map(([path, file]) => [placeId(path), { path, place: file.data }]));
}

// The places a place is within, from the outermost in: [[id, place]].
function within(places, place) {
  const outer = [];
  for (let id = place.within; id && places.has(id) && !outer.some(([o]) => o === id); id = places.get(id).place.within)
    outer.unshift([id, places.get(id).place]);
  return outer;
}

// The places, each followed by those within it, by name at each level: [[id, path, place, depth]].
function placesInOrder(places) {
  const byName = (ids) => ids.sort((a, b) => places.get(a).place.name.localeCompare(places.get(b).place.name));
  const inside = (id) => byName([...places.keys()].filter((i) => places.get(i).place.within === id));
  const order = [];
  const visit = (id, depth) => {
    order.push([id, places.get(id).path, places.get(id).place, depth]);
    for (const i of inside(id)) visit(i, depth + 1);
  };
  for (const id of byName([...places.keys()].filter((i) => !places.has(places.get(i).place.within ?? ""))))
    visit(id, 0);
  return order;
}

// A place's screen: what it is and where, to the senses, and its pictures.
function placeScreen(id, places, files, href, asset) {
  const { path, place } = places.get(id);
  const outer = within(places, place);
  const inside = placesInOrder(places).filter(([, , p]) => p.within === id).map(([i, , p]) => [i, p]);
  const links = (list) => {   // [[id, place]]
    const ul = element("ul", null, "links");
    for (const [i, p] of list) {
      const li = element("li");
      li.append(link(placeHref(href, i), p.name));
      ul.append(li);
    }
    return ul;
  };
  const where = element("div", null, "pair");
  where.append(
    field("Within", outer.length ? links([outer.at(-1)]) : null, "Not within another place."),
    field("Places within it", inside.length ? links(inside) : null, "No places within it."));
  const beside = element("div", null, "beside");
  const about = element("div");
  about.append(field("Description", text(place.description), "No description yet."), where);
  beside.append(about, picture(place.picture, "No picture yet", asset, "wide"));

  const senses = place.senses ?? {};
  const sense = (key, name) => field(name, text(senses[key]), `No ${name.toLowerCase()} yet.`);
  const pairs = [["sight", "Sight", "sound", "Sound"], ["smell", "Smell", "touch", "Touch"],
    ["temperature", "Temperature", "mood", "Mood"]].map(([a, an, b, bn]) => {
    const pair = element("div", null, "pair");
    pair.append(sense(a, an), sense(b, bn));
    return pair;
  });

  const pictures = gallery((place.gallery ?? []).map(({ picture: shown, caption }) => [shown, caption]), asset);
  return {
    workspace: [screenHead("Place", place.name), shows(path, panel(null, null, beside)),
      shows(path, panel("Senses", null, ...pairs)),
      shows(path, panel("Gallery", null, pictures.children.length ? pictures : element("p", "No pictures yet.", "none"))),
      shows(path, roomsOfPlace(files, id, href)), shows(path, usedIn(files, "places", id, href)),
      shows(path, factsAbout(files, "place", id, href))],
    crumbs: [...outer.map(([i, p]) => [p.name, placeHref(href, i)]), [place.name]],
  };
}

// The addresses of a place's screen (#/projects/ID/places/PLACE) and of a
// room's (#/projects/ID/room/ROOM).
function placeHref(href, id) {
  return href("places", id);
}

function roomHref(href, id) {
  return href("room", id);
}

function roomId(path) {
  return path.replace(/^rooms\//, "").replace(/\.json$/, "");
}

// The rooms by id, each with its path and content.
function roomsOf(files) {
  return new Map(ofPart(files, "room").map(([path, file]) => [roomId(path), { path, room: file.data }]));
}

// A room's layout (room.schema.json), drawn: its floor, with how big
// characters are on each shape and the shapes closed when the game begins;
// the layers drawn in front of characters; its spots by kind, each with
// where the player stands to use it and the way they face; its named
// points; and where each screen ends. Every position is a proportion of
// the room, a screen being 16 by 10 (the engine's room view, 320 by 200).
// Hovering a spot says what it is; a way out or an item opens its screen.
const SVG = "http://www.w3.org/2000/svg";
const SCREEN = { width: 16, height: 10 };

function svg(tag, attributes = {}, text_ = null) {
  const node = document.createElementNS(SVG, tag);
  for (const [k, v] of Object.entries(attributes)) node.setAttribute(k, v);
  if (text_ !== null) node.textContent = text_;
  return node;
}

function layoutDrawing(id, room, files, href) {
  const layout = room.layout;
  const solved = solvedIn(files, id);
  const height = 340;
  const width = Math.round(height * layout.screens * SCREEN.width / SCREEN.height);
  const at = ([x, y]) => [x * width, y * height];
  const points = (list) => list.map((p) => at(p).join(",")).join(" ");
  const drawing = svg("svg", { width: width + 2, height: height + 2, viewBox: `-1 -1 ${width + 2} ${height + 2}`,
    class: "layout" });
  drawing.append(svg("rect", { x: 0, y: 0, width, height, class: "room-edge" }));
  for (let s = 1; s < layout.screens; s++) {
    const x = s * height * SCREEN.width / SCREEN.height;
    drawing.append(svg("line", { x1: x, y1: 0, x2: x, y2: height, class: "screen-edge" }));
  }
  for (const shape of layout.floor ?? []) {
    const g = svg("g", { class: `floor${shape.closed ? " closed" : ""}` });
    g.append(svg("polygon", { points: points(shape.corners) }));
    const [cx, cy] = shape.corners.map(at).reduce(([a, b], [x, y]) => [a + x / 4, b + y / 4], [0, 0]);
    const size = shape.size === undefined ? null : typeof shape.size === "number" ? `${Math.round(shape.size * 100)}%`
      : `${Math.round(shape.size.back * 100)}% → ${Math.round(shape.size.front * 100)}%`;
    g.append(svg("text", { x: cx, y: cy, "text-anchor": "middle" }, [shape.closed ? "closed" : null, size]
      .filter(Boolean).join(" · ")));
    g.dataset.tip = JSON.stringify({ title: "Floor", rows: [
      shape.closed ? (shape.only_the_player
        ? "Closed to the player's character when the game begins, until the game opens it; others walk here."
        : "Closed when the game begins: nobody walks here until the game opens it.") : "Where characters walk.",
      ...(size ? [["How big characters are", [size]]] : [])] });
    drawing.append(g);
  }
  for (const layer of layout.layers ?? []) {
    const g = svg("g", { class: "layer" });
    g.append(svg("polygon", { points: points(layer.shape) }));
    g.dataset.tip = JSON.stringify({ title: layer.name ?? "In front", rows: ["Drawn in front of the characters who walk behind it."] });
    drawing.append(g);
  }
  for (const spot of layout.spots ?? []) {
    const kind = spot.exit ? "exit" : spot.item ? "item" : spot.scenery ? "scenery" : "fixture";
    const target = spot.exit ? roomHref(href, spot.exit) : spot.item ? thingHref(href, "items", spot.item) : null;
    const g = svg(target ? "a" : "g", { class: `spot ${kind}` });
    if (target) g.setAttribute("href", target);
    const [x, y] = at([spot.area[0], spot.area[1]]);
    g.append(svg("rect", { x, y, width: spot.area[2] * width, height: spot.area[3] * height }));
    g.append(svg("text", { x: x + 3, y: y - 4 }, spot.name));
    if (spot.stand) {
      const [sx, sy] = at(spot.stand);
      g.append(svg("circle", { cx: sx, cy: sy, r: 4 }));
      const [dx, dy] = { left: [-1, 0], right: [1, 0], back: [0, -1], front: [0, 1] }[spot.facing] ?? [0, 0];
      if (dx || dy) g.append(svg("line", { x1: sx, y1: sy, x2: sx + dx * 12, y2: sy + dy * 12 }));
    }
    const rows = [kind === "exit" ? ["A way out to", [nameOf(files, "rooms", spot.exit)]]
      : kind === "item" ? ["An item lying here", [nameOf(files, "items", spot.item),
        spot.later ? "once a chapter's start or a puzzle puts it here" : "from the start"]]
        : kind === "scenery" ? "Scenery: it changes how it looks, but can't be clicked." : "Part of the room, to look at or use."];
    if (spot.states) rows.push(["How it can look", spot.states]);
    const here = solved.filter(({ puzzle }) => puzzle.solved_by.on.spot === spot.id);
    if (here.length) rows.push(["Puzzles solved here", here.map(({ puzzle }) => `${puzzle.name}: ${solvedAs(files, puzzle.solved_by)}`)]);
    if (spot.stand) rows.push(`The player stands at the dot to use it${spot.facing ? `, facing ${spot.facing}` : ""}.`);
    g.dataset.tip = JSON.stringify({ title: spot.name, rows });
    drawing.append(g);
  }
  for (const point of layout.points ?? []) {
    const [px, py] = at(point.at);
    const g = svg("g", { class: "point" });
    g.append(svg("path", { d: `M${px - 5},${py - 5}L${px + 5},${py + 5}M${px - 5},${py + 5}L${px + 5},${py - 5}` }),
      svg("text", { x: px + 8, y: py + 4 }, point.id));
    const standing = placedIn(files, id).filter((p) => p.point === point.id);
    g.dataset.tip = JSON.stringify({ title: point.id, rows: ["A point the game walks or puts characters to.",
      ...(standing.length ? [["Characters placed here", [...new Set(standing.map((p) => nameOf(files, "characters", p.character)))]]] : [])] });
    drawing.append(g);
  }
  const holder = element("div", null, "chart-scroll");
  holder.append(drawing);
  const legend = element("div", null, "timeline-legend layout-legend");
  for (const [className, words] of [["floor", "The floor, where characters walk, with how big they are"],
    ["closed", "Floor closed when the game begins"], ["layer", "Drawn in front of characters"],
    ["exit", "Ways out"], ["item", "Items lying here"], ["fixture", "Parts of the room"], ["scenery", "Scenery"]]) {
    const span = element("span");
    span.append(element("span", null, `swatch layout-${className}`), words);
    legend.append(span);
  }
  const both = element("div");
  both.append(legend, holder);
  return both;
}

// A room's screen: what it shows, its place, its exits and its picture, its layout,
// and where its place is in the puzzles.
function roomScreen(id, files, href, asset) {
  const { path, room } = roomsOf(files).get(id);
  const places = placesOf(files);
  const exits = element("ul", null, "relations");
  for (const exit of room.exits ?? []) {
    const li = element("li");
    li.append(link(roomHref(href, exit.to), nameOf(files, "rooms", exit.to)));
    if (exit.through) li.append(element("p", `through ${exit.through}`));
    exits.append(li);
  }
  const place = element("p");
  place.append(link(placeHref(href, room.place), places.get(room.place)?.place.name ?? room.place));
  const about = element("div");
  about.append(field("Description", text(room.description), "No description yet."),
    field("Shows part of", place, ""), field("Exits", exits.children.length ? exits : null, "No exits yet."));
  const beside = element("div", null, "beside");
  // A room's picture has no fixed shape: it is usually as wide as the room.
  beside.append(about, picture(room.picture, "No picture yet", asset));
  return {
    workspace: [screenHead("Room", room.name), shows(path, panel(null, null, beside)),
      shows(path, panel("Layout", null, room.layout ? layoutDrawing(id, room, files, href)
        : element("p", "No layout yet: the room's geometry before any art, where its floor and what the player "
          + "clicks are.", "none"))),
      solvedHere(id, files, href),
      standingHere(id, files, href),
      shows(path, usedIn(files, "places", room.place, href))],
    crumbs: [[room.name]],
  };
}

// The puzzles solved in a room, as a panel of its screen: each with how the
// player solves it and its chapter.
function solvedHere(id, files, href) {
  const chapters = chaptersById(files);
  const ul = element("ul", null, "relations");
  for (const { chapterId, puzzle } of solvedIn(files, id)) {
    const li = element("li");
    const chapter = chapters.get(chapterId);
    li.append(link(puzzleHref(href, chapterId, puzzle.id), puzzle.name),
      element("p", `${solvedAs(files, puzzle.solved_by)} · ${chapter ? chapterName(chapter) : chapterId}`));
    ul.append(li);
  }
  return panel("Puzzles solved here", null, ul.children.length ? ul
    : element("p", "No puzzle says it is solved here yet.", "none"));
}

// Where the chapters' starts and the puzzles place characters in a room:
// [{character, point, chapterId, puzzle}], puzzle null for a chapter's start.
function placedIn(files, roomId) {
  const out = [];
  const charts = chartsOf(files);
  for (const chapterId of inChapterOrder(files)) {
    const chart_ = charts.get(chapterId);
    const sources = [[null, chart_.start?.gives], ...stepsOf(chart_).map((p) => [p, p.gives])];
    for (const [puzzle, gives] of sources)
      for (const entry of gives?.characters ?? [])
        if (entry?.room === roomId) out.push({ character: entry.id, point: entry.point, chapterId, puzzle });
  }
  return out;
}

// The characters the chapters' starts and the puzzles place in a room, as a panel of its screen.
function standingHere(id, files, href) {
  const chapters = chaptersById(files);
  const ul = element("ul", null, "relations");
  for (const { character, point, chapterId, puzzle } of placedIn(files, id)) {
    const li = element("li");
    const chapter = chapters.get(chapterId);
    const named = chapter ? chapterName(chapter) : chapterId;
    li.append(link(href("characters", character), nameOf(files, "characters", character)),
      element("p", `At ${point} · ${puzzle ? `once ${puzzle.name} is solved (${named})` : `as ${named} begins`}`));
    ul.append(li);
  }
  return panel("Characters here", null, ul.children.length ? ul
    : element("p", "No chapter's start or puzzle places a character here yet.", "none"));
}

// The rooms of a place, as a panel of its screen.
function roomsOfPlace(files, id, href) {
  const ul = element("ul", null, "links");
  for (const [r, { room }] of roomsOf(files)) {
    if (room.place !== id) continue;
    const li = element("li");
    li.append(link(roomHref(href, r), room.name));
    ul.append(li);
  }
  return panel("Played in these rooms", link(href("rooms", WHOLE), "Rooms →"),
    ul.children.length ? ul : element("p", "No room shows it yet: the player never stands here.", "none"));
}

// What the map's pop-ups say of a room, by whether the player can reach it.
const REACH_WORDS = {
  reached: "Every player can go here at this moment.",
  some: "Only some players can go here at this moment: those who did something optional.",
  closed: "The player can't go here at this moment.",
  unknown: "Not known: a chapter before this one has a problem.",
};

// The rooms, laid out as a map by the sides of their ways out, each
// labelled with the place it shows part of, inside the outlines of its
// places; doors and stairs on the edges rooms share, and the other ways
// (travel above all) as lines (with an arrow where a way goes one way only). At a point of the story (a chapter's
// beginning or end), the rooms every player can reach are lit, those only
// some can reach are striped, those none can reach yet are dimmed, and an
// exit into a room that can't be reached is dashed: a way that is closed
// there. Hovering a room says why.
function roomsScreen(puzzles, files, href, scope, moment) {
  const everyRoom = roomsOf(files);
  const places = placesOf(files);
  const chapters = chaptersById(files);
  const played = puzzles.chapters.filter((c) => chapters.has(c.chapter));
  const inChapter = played.find((c) => c.chapter === scope);
  // The moments to look at: the whole game's chapters' beginnings and ends, or one chapter's beginning, its
  // course and its end.
  const MOMENTS = { begins: ["Beginning", "at_start"], during: ["During", "during"], ends: ["End", "at_end"] };
  const points = inChapter ? ["begins", "during", "ends"].map((m) => [inChapter, m])
    : played.flatMap((c) => [[c, "begins"], [c, "ends"]]);
  const [pick, pickMoment] = inChapter ? [inChapter.chapter, moment] : (moment ?? "").split(":");
  const point = points.find(([c, m]) => c.chapter === pick && m === pickMoment) ?? points[0];
  // In a chapter, the rooms the player reaches at some point in it, and those of the places its puzzles need.
  const needed = new Set(inChapter?.conditions.filter((c) => c.kind === "places" && c.needed_by.length).map((c) => c.id));
  const rooms = new Map([...everyRoom].filter(([r, { room }]) => !inChapter
    || inChapter.rooms.some((x) => x.id === r && ["always", "some"].includes(x.during))
    || [...needed].some((p) => { for (let q = room.place, seen = new Set(); q && !seen.has(q); seen.add(q), q = places.get(q)?.place.within) if (q === p) return true; return false; })));
  const intro = element("p", "Rooms are the screens of the game: what the player sees and walks around in. Each "
    + "shows part of one of the story's places, named under it; places of several rooms are outlined around them. "
    + "Rooms sit where their ways out lead: a door or a stair joins rooms side by side, a line joins rooms further "
    + "apart, dotted where the way is a ride rather than a walk. Pick a moment to see where the player can go then.",
  "timeline-intro");
  if (!rooms.size) return [intro, element("p", inChapter ? "No rooms in this chapter yet." : "No rooms yet.", "none")];

  // The moments, as a track under the story spine: in the whole game, a
  // cell under each of its chapters, split into its beginning and its end
  // (empty for a chapter the puzzles don't know yet), and an empty one under
  // "Whole game"; in a chapter, its beginning, its course and its end. The
  // arrow keys step from one moment to the next.
  const moments = element("nav", null, `moments${inChapter ? " within" : ""}`);
  moments.setAttribute("aria-label", "Moments of the story");
  const momentLink = (c, m, words) => {
    const a = link(inChapter ? href("rooms", scope, m) : href("rooms", WHOLE, `${c.chapter}:${m}`), words);
    a.title = `${MOMENTS[m][0]} of ${chapterName(chapters.get(c.chapter))}`;
    if (point && c.chapter === point[0].chapter && m === point[1]) {
      a.className = "on";
      a.setAttribute("aria-current", "true");
    }
    return a;
  };
  if (inChapter) for (const [c, m] of points) moments.append(momentLink(c, m, MOMENTS[m][0]));
  else {
    moments.append(element("span", null, "slot"));
    for (const { chapter } of chapters.values()) {
      const cell = element("div", null, "cell");
      const c = played.find((x) => x.chapter === chapter.id);
      if (c) cell.append(momentLink(c, "begins", "begins"), momentLink(c, "ends", "ends"));
      else cell.title = "Not known to the puzzles yet";
      moments.append(cell);
    }
  }
  moments.addEventListener("keydown", (event) => {
    if (!["ArrowLeft", "ArrowRight"].includes(event.key)) return;
    const links = [...moments.querySelectorAll("a")];
    const at = links.indexOf(document.activeElement);
    const from = at >= 0 ? at : links.findIndex((a) => a.classList.contains("on"));
    const next = links[from + (event.key === "ArrowRight" ? 1 : -1)];
    if (!next) return;
    event.preventDefault();
    next.focus();
    next.click();
  });
  const reach = new Map((point?.[0].rooms ?? []).map((r) => [r.id, r[MOMENTS[point[1]][1]]]));
  const state = (r) => !point ? "" : { always: "reached", some: "some", never: "closed" }[reach.get(r)] ?? "unknown";

  // The layout, from the sides of the ways out: from the room the story
  // begins in, each room a way leads to sits on that way's side (back and
  // up above, front and down below), the nearest free cell that way; a way
  // without a side takes the first free side; rooms reached only by travel,
  // or by no way at all, start a group of their own, further right.
  const STEP = { left: [-1, 0], right: [1, 0], back: [0, -1], front: [0, 1], up: [0, -1], down: [0, 1],
    "back-left": [-1, -1], "back-right": [1, -1], "front-left": [-1, 1], "front-right": [1, 1] };
  const ways = new Map([...rooms.keys()].map((r) => [r, []]));   // room -> [{to, side, through, oneWay}]
  for (const [r, { room }] of rooms)
    for (const exit of room.exits ?? []) if (rooms.has(exit.to)) ways.get(r).push({ ...exit, oneWay: !!exit.one_way });
  const spot = new Map();   // room -> [x, y]
  const taken = new Map();  // "x,y" -> room
  const put = (r, x, y) => { spot.set(r, [x, y]); taken.set(`${x},${y}`, r); };
  const right = () => Math.max(-1, ...[...spot.values()].map(([x]) => x)) + 2;
  const first = (inChapter?.room && rooms.has(inChapter.room) ? inChapter.room : null)
    ?? puzzles.chapters.find((c) => c.room && rooms.has(c.room))?.room;
  const order = [...rooms.keys()].sort((a, b) => (a === first ? -1 : b === first ? 1 : a.localeCompare(b)));
  for (const start of order) {
    if (spot.has(start)) continue;
    put(start, right(), 0);
    for (const queue = [start]; queue.length;) {
      const r = queue.shift();
      const [x, y] = spot.get(r);
      const all = [...ways.get(r), ...[...ways].flatMap(([from, list]) => list.filter((w) => w.to === r)
        .map((w) => ({ to: from, side: { left: "right", right: "left", back: "front", front: "back", up: "down",
          down: "up", travel: "travel", "back-left": "front-right", "front-right": "back-left",
          "back-right": "front-left", "front-left": "back-right" }[w.side] })))];
      for (const way of all) {
        if (spot.has(way.to)) continue;
        if (way.side === "travel") continue;   // placed after the walk around it
        const sides = way.side ? [way.side] : ["right", "front", "left", "back"];
        let placed = false;
        for (const side of sides) {
          const [dx, dy] = STEP[side];
          for (let k = 1; k < 20 && !placed; k++) {
            if (taken.has(`${x + dx * k},${y + dy * k}`)) continue;
            put(way.to, x + dx * k, y + dy * k);
            placed = true;
          }
          if (placed) break;
        }
        queue.push(way.to);
      }
      if (!queue.length) {   // then what this group reaches by travel, as groups of their own
        const travel = [...spot.keys()].flatMap((p) => ways.get(p).filter((w) => w.side === "travel" && !spot.has(w.to))
          .map((w) => [w.to, spot.get(p)[1]]));
        if (travel.length) {
          put(travel[0][0], right(), travel[0][1]);
          queue.push(travel[0][0]);
        }
      }
    }
  }
  const [minX, minY] = [Math.min(...[...spot.values()].map(([x]) => x)), Math.min(...[...spot.values()].map(([, y]) => y))];
  for (const [r, [x, y]] of spot) spot.set(r, [x - minX, y - minY]);

  const inside = (place, container) => {
    for (let p = place, seen = new Set(); p && !seen.has(p); seen.add(p), p = places.get(p)?.place.within)
      if (p === container) return true;
    return false;
  };
  // Places of two rooms or more outline their rooms, those within others
  // inside them (a place of one room is named on the room itself).
  const outlined = [...places.keys()].filter((p) => [...rooms.values()].filter(({ room }) => inside(room.place, p)).length > 1);
  const depthOf = (p) => {   // how many outlined places it is within
    let d = 0;
    for (let q = places.get(p)?.place.within, seen = new Set(); q && places.has(q) && !seen.has(q);
      seen.add(q), q = places.get(q).place.within) if (outlined.includes(q)) d++;
    return d;
  };
  const deepest = Math.max(0, ...outlined.map(depthOf));
  const CELL = { width: 168, height: 64, column: 168 + 24 + 16 * (deepest + 1), row: 64 + 28 + 16 * (deepest + 1) };
  const margin = 16 * (deepest + 1) + 8;
  const cellAt = ([x, y]) => [margin + x * CELL.column, margin + 10 + y * CELL.row];
  const box = element("div", null, "map");
  const [cols, rows] = [Math.max(...[...spot.values()].map(([x]) => x)) + 1, Math.max(...[...spot.values()].map(([, y]) => y)) + 1];
  box.style.width = `${margin * 2 + (cols - 1) * CELL.column + CELL.width}px`;
  box.style.height = `${margin * 2 + 10 + (rows - 1) * CELL.row + CELL.height + 48}px`;
  for (const p of outlined.sort((a, b) => depthOf(a) - depthOf(b))) {
    const mine = [...rooms].filter(([, { room }]) => inside(room.place, p)).map(([r]) => cellAt(spot.get(r)));
    const pad = 16 * (deepest - depthOf(p)) + 8;
    const outline = element("div", null, "map-place");
    const [x0, y0] = [Math.min(...mine.map(([x]) => x)) - pad, Math.min(...mine.map(([, y]) => y)) - pad];
    outline.style.left = `${x0}px`;
    outline.style.top = `${y0}px`;
    outline.style.width = `${Math.max(...mine.map(([x]) => x)) + CELL.width + pad - x0}px`;
    outline.style.height = `${Math.max(...mine.map(([, y]) => y)) + CELL.height + pad - y0}px`;
    outline.append(link(placeHref(href, p), places.get(p).place.name));
    box.append(outline);
  }
  for (const [r, { room }] of rooms) {
    const [x, y] = cellAt(spot.get(r));
    const a = link(roomHref(href, r));
    a.className = `map-room ${state(r)}`;
    Object.assign(a.style, { left: `${x}px`, top: `${y}px`, width: `${CELL.width}px`, height: `${CELL.height}px` });
    a.append(element("strong", room.name), element("small", places.get(room.place)?.place.name ?? room.place));
    if (point) a.dataset.tip = JSON.stringify({ rows: [REACH_WORDS[state(r)]] });
    box.append(a);
  }

  // The ways: between rooms side by side, a door on the edge they share (a
  // stair where it goes up or down); otherwise, and by travel, a line below.
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.classList.add("map-ways");
  svg.setAttribute("width", box.style.width.replace("px", ""));
  svg.setAttribute("height", box.style.height.replace("px", ""));
  svg.innerHTML = '<defs><marker id="way" viewBox="0 0 10 10" refX="10" refY="5" markerWidth="7" markerHeight="7" '
    + 'orient="auto"><path d="M0 0L10 5L0 10z"/></marker></defs>';
  const drawn = new Set();
  for (const [r, list] of ways) {
    for (const way of list) {
      const pair = [r, way.to].sort().join(" ");
      if (drawn.has(pair)) continue;
      drawn.add(pair);
      const closed = point && [r, way.to].some((x) => state(x) === "closed");
      const [a, b] = [spot.get(r), spot.get(way.to)];
      const [[ax, ay], [bx, by]] = [cellAt(a), cellAt(b)];
      const back = ways.get(way.to).some((w) => w.to === r);
      const neighbours = Math.abs(a[0] - b[0]) + Math.abs(a[1] - b[1]) === 1 && way.side !== "travel";
      if (neighbours) {
        const door = element("span", null, `map-door${a[0] === b[0] ? " across" : ""}${["up", "down"].includes(way.side) ? " stair" : ""}${closed ? " closed" : ""}`);
        if (a[1] === b[1]) {   // side by side: in the gap between them
          door.style.left = `${Math.max(ax, bx) - (CELL.column - CELL.width) / 2 - 5}px`;
          door.style.top = `${ay + CELL.height / 2 - 12}px`;
        } else {               // one above the other
          door.style.left = `${ax + CELL.width / 2 - 12}px`;
          door.style.top = `${Math.max(ay, by) - (CELL.row - CELL.height) / 2 - 5}px`;
        }
        if (["up", "down"].includes(way.side)) door.textContent = "↕";
        door.dataset.tip = JSON.stringify({ rows: [`${way.through ? `Through ${way.through}` : "A way"}${back ? "" : ", one way only"}.`] });
        box.append(door);
        continue;
      }
      const [x1, y1, x2, y2] = [ax + CELL.width / 2, ay + CELL.height, bx + CELL.width / 2, by + CELL.height];
      const floor = margin + 10 + (rows - 1) * CELL.row + CELL.height;   // below every room
      const dip = floor + margin + 6;   // below the outlines too
      const turn = 10 * Math.sign(x2 - x1);   // down, along below the rooms, up, with rounded corners
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", `M${x1} ${y1} V${dip - 10} Q${x1} ${dip} ${x1 + turn} ${dip} H${x2 - turn} `
        + `Q${x2} ${dip} ${x2} ${dip - 10} V${y2}`);
      if (way.side === "travel") path.classList.add("travel");
      if (closed) path.classList.add("closed");
      if (!back) path.setAttribute("marker-end", "url(#way)");
      svg.append(path);
      if (way.through) {
        const label = element("span", way.through, "map-way-label");
        label.style.left = `${(x1 + x2) / 2}px`;
        label.style.top = `${dip - 6}px`;
        box.append(label);
      }
    }
  }
  box.prepend(svg);
  const legend = element("div", null, "timeline-legend");
  for (const [className, words] of [["reached", "The player can go here"], ["some", "Only some players can go here"],
    ["closed", "Not yet, or not any more"]]) {
    const span = element("span");
    span.append(element("span", null, `map-swatch ${className}`), words);
    legend.append(span);
  }
  const way = element("span");
  way.append(element("span", null, "map-swatch way"), "A way closed at this moment");
  legend.append(way);
  const holder = element("div", null, "chart-scroll");
  holder.append(box);
  // In the whole game, the rooms no chapter reaches yet: unfinished design, or rooms to cut.
  const unreached = inChapter ? [] : [...everyRoom.keys()].filter((r) => played.length
    && played.every((c) => c.rooms.every((x) => x.id !== r || x.during === "never")));
  const loose = element("ul", null, "links");
  for (const r of unreached) {
    const li = element("li");
    li.append(link(roomHref(href, r), everyRoom.get(r).room.name));
    loose.append(li);
  }
  return [...(points.length ? [moments] : []), intro, ...(points.length ? [legend] : []), panel(null, null, holder),
    ...(unreached.length ? [panel("No chapter reaches these rooms yet", null, loose)] : [])];
}

// The game's places, each followed by those within it, as cards with
// their pictures, each on a screen of its own: #/projects/ID/places[/PLACE].
const places = {
  id: "places",
  name: "Places",
  group: "story",
  parts: ["place"],
  count: (files) => ofPart(files, "place").length,
  show({ files, at, href, asset }) {
    const [item] = at;
    const all = placesOf(files);
    if (item && all.has(item)) return placeScreen(item, all, files, href, asset);
    const intro = element("p", "Where the story happens, as the story tells it. A place can sit within another, as "
      + "a cellar sits in a house; the player plays places through rooms (see Rooms).", "timeline-intro");
    const grid = element("ul", null, "cards");
    for (const [i, path, place] of placesInOrder(all)) {
      const li = shows(path, element("li", null, "card"));
      const body = element("div", null, "card-text");
      body.append(element("strong", place.name));
      const outer = within(all, place);
      if (outer.length) body.append(element("p", `in ${outer.map(([, p]) => p.name).reverse().join(", ")}`));
      li.append(link(placeHref(href, i), thumb(place.picture, asset), body));
      grid.append(li);
    }
    const list = [intro, all.size ? grid : element("p", "No places yet.", "none")];
    if (item) return { workspace: [element("p", `There is no place ${item}.`, "notice"), ...list] };
    return { workspace: list };
  },
  changes({ path, before, after, href }) {
    const id = placeId(path);
    const name = (after ?? before)?.name ?? id;
    const entry = { subject: name, section: "Place" };
    if (!before) return [{ ...entry, detail: "added", href: placeHref(href, id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("places") }];
    const detail = changed(before, after, { name: "name", description: "description", within: "where it is",
      senses: "senses", picture: "picture", gallery: "gallery" });
    return detail ? [{ ...entry, detail, href: placeHref(href, id) }] : [];
  },
};

// The visual direction (visuals.json): the direction, the palette with its key
// colours, the influences.
function artDirection(visuals) {
  const palette = visuals.palette ?? {};
  const swatches = element("ul", null, "swatches");
  for (const colour of palette.colours ?? []) {
    const li = element("li");
    const chip = element("i");
    chip.style.background = colour.rgb;
    li.append(chip, element("strong", colour.name), element("code", colour.rgb.toUpperCase()));
    swatches.append(li);
  }
  const colours = element("div");
  colours.append(...[text(palette.description), swatches.children.length ? swatches : null].filter(Boolean));

  const influences = element("ul", null, "named");
  for (const influence of visuals.influences ?? []) {
    const li = element("li");
    li.append(element("strong", influence.name), text(influence.takes) ?? element("p", "Nothing taken yet.", "none"));
    influences.append(li);
  }
  return [screenHead(null, "Visual direction"), shows("visuals.json", panel(null, null,
    field("Direction", text(visuals.direction), "No direction yet."),
    field("Palette", colours.children.length ? colours : null, "No palette yet."),
    field("Influences", influences.children.length ? influences : null, "No influences yet.")))];
}

// The artwork's direction (visuals.json): how its pictures are rendered,
// and how detailed.
function artwork(visuals) {
  const direction = visuals.artwork ?? {};
  return [screenHead(null, "Artwork"), shows("visuals.json", panel(null, null,
    field("Rendering", text(direction.rendering), "No rendering yet."),
    field("Detail", text(direction.detail), "No detail yet.")))];
}

// A screen's tabs: links under its title to the parts of what it shows,
// each at its own address, the one shown marked.
function tabs(label, entries, current) {
  const nav = element("nav", null, "tabs");
  nav.setAttribute("aria-label", label);
  for (const [name, href, id] of entries) {
    const a = link(href, name);
    if (id === current) {
      a.className = "on";
      a.setAttribute("aria-current", "page");
    }
    nav.append(a);
  }
  return nav;
}

// The direction of the game's own images (visuals.json's in_game), in three
// tabs: its pictures, its animation and its interface.
const IN_GAME = [
  { id: "pictures", name: "Pictures", fields: [["Rendering", "rendering"], ["Detail", "detail"], ["Colours", "colours"],
    ["Rooms", "rooms"], ["Characters", "characters"], ["Items", "items"], ["Special screens", "special_screens"]] },
  { id: "animation", name: "Animation" },
  { id: "interface", name: "Interface", fields: [["Screen", "screen"], ["Verbs", "verbs"], ["Inventory", "inventory"],
    ["Sentence", "sentence"], ["Choices", "choices"], ["Look", "look"]] },
];

function inGame(visuals, tab, href) {
  const direction = visuals.in_game ?? {};
  const shown = IN_GAME.find((t) => t.id === tab);
  const nav = tabs("In-game", IN_GAME.map((t) => [t.name, href("visuals", "in-game", t.id), t.id]), tab);
  const fields = shown.fields
    ? shown.fields.map(([label, key]) => field(label, text(direction[shown.id]?.[key]), `No ${label.toLowerCase()} yet.`))
    : [field("Style", text(direction.animation), "No style yet.")];
  return [screenHead(null, "In-game"), nav, shows("visuals.json", panel(null, null, ...fields))];
}

// How the game looks: its sections in the rail, the visual direction first,
// the in-game direction's tabs under its section:
// #/projects/ID/visuals[/SECTION[/TAB]].
const visuals = {
  id: "visuals",
  name: "Visuals",
  group: "art",
  parts: ["visuals"],
  sections: [{ id: "direction", name: "Direction" }, { id: "artwork", name: "Artwork" }, { id: "in-game", name: "In-game" }],
  show({ files, at, href }) {
    const [section = "direction", tab = IN_GAME[0].id] = at;
    const name = this.sections.find((s) => s.id === section)?.name;
    if (!name) return { workspace: [element("p", `There is no section ${section}.`, "notice")] };
    const visuals = data(files, "visuals.json");
    if (section !== "in-game") return { workspace: (section === "direction" ? artDirection : artwork)(visuals), crumbs: [[name]] };
    const shown = IN_GAME.find((t) => t.id === tab);
    if (!shown) return { workspace: [element("p", `There is no tab ${tab}.`, "notice")], crumbs: [[name, href("visuals", section)]] };
    return { workspace: inGame(visuals, tab, href), crumbs: [[name, href("visuals", section)], [shown.name]] };
  },
  changes({ before, after, href }) {
    const fields = (t) => Object.fromEntries(t.fields.map(([label, key]) => [key, label.toLowerCase()]));
    return [
      ["Visual direction", ["direction"], changed(before, after, { direction: "direction", palette: "palette", influences: "influences" })],
      ["Artwork", ["artwork"], changed(before?.artwork, after?.artwork, { rendering: "rendering", detail: "detail" })],
      ["In-game pictures", ["in-game", "pictures"], changed(before?.in_game?.pictures, after?.in_game?.pictures, fields(IN_GAME[0]))],
      ["In-game animation", ["in-game", "animation"], changed(before?.in_game, after?.in_game, { animation: "style" })],
      ["In-game interface", ["in-game", "interface"], changed(before?.in_game?.interface, after?.in_game?.interface, fields(IN_GAME[2]))],
    ].filter(([, , detail]) => detail).map(([name, at, detail]) => ({ subject: name, section: "Visuals", detail, href: href("visuals", ...at) }));
  },
};

// The items' ids are their files' names: items/ID.json; and the facts': facts/ID.json.
function itemId(path) {
  return path.replace(/^items\//, "").replace(/\.json$/, "");
}

function factId(path) {
  return path.replace(/^facts\//, "").replace(/\.json$/, "");
}

// The chapters, by id, each with its number: Map(id -> {chapter, number}).
function chaptersById(files) {
  return new Map(chaptersOf(files).map((chapter, i) => [chapter.id, { chapter, number: i + 1 }]));
}

// A chapter as the puzzles name it: its number and title.
function chapterName({ chapter, number }) {
  return `${number}. ${chapter.title ?? chapter.id}`;
}

// A chart's puzzles, then the events the game makes happen by itself (each marked event): its steps.
function stepsOf(chart_) {
  return [...(chart_?.puzzles ?? []), ...(chart_?.events ?? []).map((e) => ({ ...e, event: true }))];
}

// Each chapter's puzzles, its chart (puzzles/CHAPTER.json), by the chapter's id.
function chartsOf(files) {
  return new Map(ofPart(files, "puzzles").map(([path, file]) => [path.replace(/^puzzles\//, "").replace(/\.json$/, ""),
    file.data]));
}

// A chapter's part of the puzzles' map (maniac.projects.puzzles), if the server mapped it.
function mapOf(puzzles, chapterId) {
  return puzzles.chapters.find((c) => c.chapter === chapterId);
}

// What can be so (puzzles.schema.json), by kind: items held, places open,
// characters there, facts true, each kind's things in the folder of its
// name. Facts have their screens among the puzzles; the others in the
// domain of their kind's name.
const KINDS = [["items", "Items held"], ["places", "Places open"], ["characters", "Characters there"], ["facts", "Facts"],
  ["verbs", "Verbs had"], ["lying", "Items lying"], ["playable", "Protagonists playable"]];

// The kinds of facts (fact.schema.json), in the order they are shown.
const FACT_KINDS = [["knowledge", "Knowledge"], ["mind", "Minds"], ["state", "States"], ["event", "Events"]];

// The conditions a puzzle (or a start) needs, gives or takes: [[kind, id]].
// [[kind, id, count, entry]]: the count only for a countable item given by
// number, the entry as written (a character's with the room and point they stand at).
function conditions(changes) {
  return KINDS.flatMap(([kind]) => (changes?.[kind] ?? [])
    .map((entry) => (typeof entry === "object" ? [kind, entry.id, entry.count, entry] : [kind, entry])));
}

// The name of one of the project's things, by its kind and id, or its id if it has none.
function nameOf(files, kind, id) {
  if (kind === "verbs") return verbsOf(files).find((v) => v.id === id)?.name ?? id;
  if (kind === "holds" || kind === "has") {   // PROTAGONIST:ITEM, PROTAGONIST:VERB; held by any of those who can meet, ANN+BO
    const [who, what] = id.split(":");
    const whom = who.split("+").map((c) => nameOf(files, "characters", c)).join(" or ");
    return `${nameOf(files, kind === "holds" ? "items" : "verbs", what)} (${whom})`;
  }
  if (kind === "playable") return nameOf(files, "characters", id);
  if (kind === "positions") {   // CHARACTER@ROOM/POINT, or CHARACTER@with/LEADER
    const [character, at] = id.split("@");
    const [roomId, point] = at.split("/");
    if (roomId === "with") return `${nameOf(files, "characters", character)} with ${nameOf(files, "characters", point)}`;
    return `${nameOf(files, "characters", character)} at ${point}, ${nameOf(files, "rooms", roomId)}`;
  }
  if (kind === "lying") {   // ROOM/SPOT: the spot's item, at the spot, in the room
    const [roomId, spotId] = id.split("/");
    const room = roomsOf(files).get(roomId)?.room;
    const spot = room?.layout?.spots?.find((s) => s.id === spotId);
    return `${spot?.item ? nameOf(files, "items", spot.item) : "?"} at ${spot?.name ?? spotId}, ${room?.name ?? roomId}`;
  }
  return data(files, `${kind}/${id}.json`).name ?? id;
}

// Whether the game has several protagonists: then who holds what and has which verb matters.
function several(files) {
  return ofPart(files, "character").filter(([, file]) => file.data.role === "protagonist").length > 1;
}

// The game's verbs (verbs.json), in the order the game shows them.
function verbsOf(files) {
  return Array.isArray(files["verbs.json"]?.data) ? files["verbs.json"].data : [];
}

// The address of a thing's screen.
function thingHref(href, kind, id) {
  return kind === "facts" ? href("fact", id) : kind === "rooms" ? roomHref(href, id)
    : kind === "places" ? placeHref(href, id) : kind === "verbs" ? href("verb", id)
      : kind === "lying" ? roomHref(href, id.split("/")[0])
        : kind === "playable" ? href("characters", id)
        : kind === "positions" ? (id.includes("@with/") ? href("characters", id.split("@with/")[1])
          : roomHref(href, id.split("@")[1].split("/")[0]))
          : kind === "holds" ? href("items", id.split(":")[1]) : kind === "has" ? href("verb", id.split(":")[1]) : href(kind, id);
}

// A condition as a tag, a link to its thing if `linked`; a fact's tag says it in full when hovered.
function tag(files, href, [kind, id, count, entry], linked) {
  const where = entry?.room ? ` (at ${entry.point}, ${nameOf(files, "rooms", entry.room)})`
    : entry?.with ? ` (with ${nameOf(files, "characters", entry.with)})`
      : entry?.to ? ` (to ${[entry.to].flat().map((c) => nameOf(files, "characters", c)).join(", ")})` : "";
  const label = `${nameOf(files, kind, id)}${count > 1 ? ` ×${count}` : ""}${where}`;
  const e = linked ? link(thingHref(href, kind, id), label) : element("span", label);
  e.className = `tag ${kind}`;
  if (kind === "facts" && data(files, `facts/${id}.json`).says) e.title = data(files, `facts/${id}.json`).says;
  return e;
}

// The address of a chapter's chart, or of one of its puzzles: #/projects/ID/puzzles/CHAPTER[/PUZZLE].
function puzzleHref(href, chapterId, id) {
  return href("puzzles", chapterId, ...(id ? [id] : []));
}

// How a puzzle is solved (its solved_by, puzzles.schema.json), as the player
// says it to the game with its verbs (verbs.json): the verb, the item and the
// verb's preposition if it takes one, then what it is done to, a spot of a
// room or an item carried.
function solvedAs(files, solved) {
  const { on } = solved;
  const target = on.item ? nameOf(files, "items", on.item) : on.character ? nameOf(files, "characters", on.character)
    : roomsOf(files).get(on.room)?.room?.layout?.spots?.find((s) => s.id === on.spot)?.name ?? on.spot;
  const verb = verbsOf(files).find((v) => v.id === solved.verb);
  const name = verb?.name ?? solved.verb;
  if (!solved.item) return `${name} ${target}`;
  return `${name} ${nameOf(files, "items", solved.item)} ${verb?.preposition ?? "with"} ${target}`;
}

// The sentence, then where it is said: in a room (linked, if `href`), or in
// the inventory; to a character, wherever they are.
function solvedWhere(files, solved, href) {
  const by = solved.by ? ` (by ${nameOf(files, "characters", solved.by)})` : "";
  if (solved.say) {   // CONVERSATION/CHOICE
    const [id, choiceId] = solved.say.split("/");
    const conversation = conversationsOf(files).get(id)?.conversation;
    const choice = choicesOf(conversation).find((c) => c.id === choiceId);
    const p = element("p", `Say “${choice?.say ?? choiceId}”, in `);
    const name = conversation?.name ?? id;
    p.append(href ? link(href("conversations", id), name) : name, by);
    return p;
  }
  if (solved.on.character) return element("p", `${solvedAs(files, solved)}${by}`);
  const p = element("p", `${solvedAs(files, solved)}, in `);
  if (solved.on.item) p.append("the inventory");
  else if (href) p.append(link(roomHref(href, solved.on.room), nameOf(files, "rooms", solved.on.room)));
  else p.append(nameOf(files, "rooms", solved.on.room));
  if (by) p.append(by);
  return p;
}

// What first gives a verb, in the chapters' order: a chapter's start (to whom
// it says), a puzzle or an event; or that nothing gives it yet.
function verbFirstGiven(files, id) {
  const chapters = chaptersById(files);
  const has = (gives) => (gives?.verbs ?? []).find((entry) => (entry?.id ?? entry) === id);
  const whom = (entry) => {
    const to = typeof entry === "object" ? [entry.to].flat() : [];
    return to.length ? ` (to ${to.map((c) => nameOf(files, "characters", c)).join(", ")})` : "";
  };
  for (const chapterId of inChapterOrder(files)) {
    const chart_ = chartsOf(files).get(chapterId);
    const chapter = chapters.get(chapterId);
    const named = chapter ? chapterName(chapter) : chapterId;
    const begins = has(chart_.start?.gives);
    if (begins) return `As ${named} begins${whom(begins)}`;
    const step = stepsOf(chart_).find((p) => has(p.gives));
    if (step) return `${step.name} (${named})${whom(has(step.gives))}`;
  }
  return "Nothing gives it yet";
}

// A verb's sentence, as the player makes it, its things said in general:
// "Use an item with something", "Push something".
function sentenceOf(verb) {
  return verb.preposition ? `${verb.name} an item ${verb.preposition} something` : `${verb.name} something`;
}

// The ids of the charts, in the chapters' order, then those of no chapter.
function inChapterOrder(files) {
  const charts = chartsOf(files);
  const chapters = chaptersById(files);
  return [...chapters.keys()].filter((c) => charts.has(c)).concat([...charts.keys()].filter((c) => !chapters.has(c)));
}

// The puzzles solved in a room, in the chapters' order: [{chapterId, puzzle}].
function solvedIn(files, roomId) {
  const charts = chartsOf(files);
  return inChapterOrder(files).flatMap((chapterId) => (charts.get(chapterId)?.puzzles ?? [])
    .filter((puzzle) => puzzle.solved_by?.on.room === roomId).map((puzzle) => ({ chapterId, puzzle })));
}

// Gameplay's views each look at the whole game (WHOLE) or at one chapter,
// as the story spine across their top picks: "Whole game", then each
// chapter in the story's order. Picking on the spine keeps the view;
// picking a view in the rail keeps where on the spine it looks.
const WHOLE = "all";

function spine(view, scope, files, href) {
  const nav = element("nav", null, "spine");
  nav.setAttribute("aria-label", "Where in the story");
  const stop = (id, overline, name) => {
    const a = link(href(view, id));
    a.append(element("small", overline), element("span", name));
    if (id === scope) a.className = "on";
    nav.append(a);
  };
  stop(WHOLE, "All chapters", "Whole game");
  for (const { chapter, number } of chaptersById(files).values()) stop(chapter.id, `Chapter ${number}`, chapter.title ?? chapter.id);
  return nav;
}

// What a chapter receives from the chapters before it that its puzzles
// need, each with where it comes from: [[condition, source]], the source
// being the last puzzle before it (or chapter start) that gives it.
function incoming(map, chapterId, files) {
  const at = map.chapters.findIndex((c) => c.chapter === chapterId);
  const mine = map.chapters[at];
  if (!mine) return [];
  const chapters = chaptersById(files);
  const names = (c) => stepsOf(chartsOf(files).get(c.chapter));
  return mine.conditions.filter((c) => c.needed_by.length && !c.start_gives && !c.made_so_by.length)
    .map((c) => {
      for (let i = at - 1; i >= 0; i--) {
        const before = map.chapters[i].conditions.find((x) => x.kind === c.kind && x.id === c.id);
        if (!before || !(before.start_gives || before.made_so_by.length)) continue;
        const chapter = chapters.get(map.chapters[i].chapter);
        const by = before.made_so_by.length
          ? names(map.chapters[i]).find((p) => p.id === before.made_so_by.at(-1))?.name ?? before.made_so_by.at(-1)
          : "its beginning";
        return [[c.kind, c.id], `${chapter ? chapterName(chapter) : map.chapters[i].chapter}, ${by}`];
      }
      return [[c.kind, c.id], null];
    })
    // A verb the player has had from the start comes from no chapter: every chapter has it.
    .filter(([[kind], from]) => kind !== "verbs" || from !== null);
}

// How the chart's puzzles follow from one another, as the map has it:
// each comes after those that give something it needs, and after the start
// (START, never a puzzle's id, which has no "_") if it needs nothing else
// but what the start gives: everything comes after the start, so it points
// only to what can be solved straight away.
const START = "_start";

function arrows(mapped) {
  return new Map((mapped?.puzzles ?? []).map((p) => [p.id, p.after.length ? p.after : [START]]));
}

// Each puzzle's row in the chart, the start's being 0: one below the lowest of what it comes after.
function rowsOf(after) {
  const rows = new Map([[START, 0]]);
  const rowOf = (id, seen = new Set()) => {
    if (rows.has(id)) return rows.get(id);
    if (seen.has(id)) return 1;   // givers in a loop: drawn, not followed
    seen.add(id);
    const row = Math.max(0, ...(after.get(id) ?? []).map((a) => rowOf(a, seen))) + 1;
    rows.set(id, row);
    return row;
  };
  [...after.keys()].forEach((id) => rowOf(id));
  return rows;
}

// A chapter's chart: its start on top, with what the chapter receives
// from the chapters before it (its tags dashed), then its puzzles in rows, each
// below what it comes after, as far down as that puts it; in a row, under
// what they come after, as far as they can. The goal, the puzzle that
// completes the chapter, stands out; the puzzles solved on only some ways
// through the chapter are optional, and look it. An arrow that passes rows
// goes down the gap nearest its ends that no puzzle stands in.
const NODE = { width: 240, height: 88, column: 264, row: 128 };

function chart(chapterId, chart_, mapped, files, href, map) {
  const after = arrows(mapped);
  const puzzles = new Map(stepsOf(chart_).map((p) => [p.id, p]));
  const solved = new Map((mapped?.puzzles ?? []).map((p) => [p.id, p.solved]));
  const rows = rowsOf(after);
  // A puzzle the map doesn't have yet (the chart changed, the map is on its way) stands in the first row.
  for (const id of puzzles.keys()) if (!rows.has(id)) rows.set(id, 1);
  const count = Math.max(...rows.values()) + 1;
  const byRow = Array.from({ length: count }, () => []);
  [START, ...puzzles.keys()].forEach((id) => byRow[rows.get(id)].push(id));
  const column = new Map();
  byRow.forEach((row, r) => {
    const under = (id) => {
      const above = (after.get(id) ?? []).map((a) => column.get(a)).filter((c) => c !== undefined);
      return above.length ? above.reduce((x, y) => x + y) / above.length : Infinity;
    };
    if (r) row.sort((a, b) => under(a) - under(b) || puzzles.get(a).name.localeCompare(puzzles.get(b).name));
    row.forEach((id, i) => column.set(id, i - (row.length - 1) / 2));
  });
  const wide = Math.max(1, ...byRow.map((row) => row.length));
  const width = wide * NODE.column - (NODE.column - NODE.width);
  const height = (count - 1) * NODE.row + NODE.height;
  const x = (c) => width / 2 + c * NODE.column - NODE.width / 2;

  const box = element("div", null, "chart");
  box.style.width = `${width}px`;
  box.style.height = `${height}px`;
  const svg = document.createElementNS("http://www.w3.org/2000/svg", "svg");
  svg.setAttribute("width", width);
  svg.setAttribute("height", height);
  svg.innerHTML = '<defs><marker id="arrowhead" viewBox="0 0 10 10" refX="8" refY="5" markerWidth="6" '
    + 'markerHeight="6" orient="auto"><path d="M0 0L10 5L0 10z"/></marker></defs>';
  const free = (lane, from, to) => byRow.slice(from, to).every((row) => row.every((id) => Math.abs(column.get(id) - lane) >= 0.5));
  const lanes = [];
  for (let lane = -wide / 2; lane <= wide / 2; lane += 0.5) lanes.push(lane);
  for (const [id, before] of after) {
    for (const a of before) {
      if (!column.has(a) || !column.has(id)) continue;
      const [c1, r1, c2, r2] = [column.get(a), rows.get(a), column.get(id), rows.get(id)];
      const [x1, y1] = [x(c1) + NODE.width / 2, r1 * NODE.row + NODE.height];
      const [x2, y2] = [x(c2) + NODE.width / 2, r2 * NODE.row - 4];
      let d;
      if (r2 > r1 + 1) {   // down a gap, between the rows it passes
        const lane = lanes.filter((l) => free(l, r1 + 1, r2))
          .sort((l, m) => Math.abs(l - c1) + Math.abs(l - c2) - Math.abs(m - c1) - Math.abs(m - c2))[0] ?? c2;
        const xl = x(lane) + NODE.width / 2;
        const [ya, yb] = [(r1 + 1) * NODE.row - 12, (r2 - 1) * NODE.row + NODE.height + 12];
        d = `M${x1} ${y1} C${x1} ${(y1 + ya) / 2} ${xl} ${(y1 + ya) / 2} ${xl} ${ya} L${xl} ${yb} `
          + `C${xl} ${(yb + y2) / 2} ${x2} ${(yb + y2) / 2} ${x2} ${y2}`;
      } else {
        const bend = (y2 - y1) / 2;
        d = `M${x1} ${y1} C${x1} ${y1 + bend} ${x2} ${y2 - bend} ${x2} ${y2}`;
      }
      const path = document.createElementNS("http://www.w3.org/2000/svg", "path");
      path.setAttribute("d", d);
      path.setAttribute("marker-end", "url(#arrowhead)");
      svg.append(path);
    }
  }
  box.append(svg);

  const place = (e, id) => {
    e.style.left = `${x(column.get(id))}px`;
    e.style.top = `${rows.get(id) * NODE.row}px`;
    e.style.width = `${NODE.width}px`;
    e.style.height = `${NODE.height}px`;
    return e;
  };
  const tags = (changes) => {
    const span = element("span", null, "tags");
    span.append(...conditions(changes).map((c) => tag(files, href, c, false)));
    return span;
  };
  const start = place(element("div", null, "node start"), START);
  const received = element("span", null, "tags received");
  for (const [condition, from] of incoming(map ?? { chapters: [] }, chapterId, files)) {
    const t = tag(files, href, condition, false);
    t.classList.add("incoming");
    t.title = from ? `From ${from}` : "From an earlier chapter";
    received.append(t);
  }
  const given = tags(chart_.start?.gives);
  const player = chart_.start?.player ? ` · playing ${nameOf(files, "characters", chart_.start.player)}` : "";
  start.append(element("small", `The chapter starts${player}`), ...(given.children.length || !received.children.length ? [given] : []),
    ...(received.children.length ? [received] : []));
  box.append(start);
  for (const [id, puzzle] of puzzles) {
    const node = place(link(puzzleHref(href, chapterId, id)), id);
    const goal = id === chart_.goal;
    node.className = `node${goal ? " goal" : ""}${puzzle.event ? " event" : ""}${["some", "never"].includes(solved.get(id)) ? " optional" : ""}`;
    if (goal) node.append(element("small", "Completes the chapter"));
    if (puzzle.event) node.append(element("small", "Happens by itself"));
    node.append(element("strong", puzzle.name), tags(puzzle.needs));
    box.append(node);
  }
  const scroll = element("div", null, "chart-scroll");
  scroll.append(box);
  if (!received.children.length) return scroll;
  const both = element("div");
  both.append(scroll, element("p", "Dashed: what the chapter's puzzles need that an earlier chapter brought. Hover one "
    + "to see which chapter and puzzle.", "chart-note"));
  return both;
}

// Conditions as tags, each linking to its thing: what a puzzle needs, gives or takes.
function conditionTags(files, href, changes) {
  const list = conditions(changes);
  if (!list.length) return null;
  const span = element("span", null, "tags wrap");
  span.append(...list.map((c) => tag(files, href, c, true)));
  return span;
}

// A puzzle's screen: where it sits in its chapter's chart, what it is, and
// what it needs, gives and takes.
function puzzleScreen(chapterId, chart_, mapped, id, files, href) {
  const byId = new Map(stepsOf(chart_).map((p) => [p.id, p]));
  const puzzle = byId.get(id);
  const chapter = chaptersById(files).get(chapterId);
  const path = `puzzles/${chapterId}.json`;
  const after = arrows(mapped);
  const links = (list) => {
    const ul = element("ul", null, "links");
    for (const other of list) {
      const li = element("li");
      li.append(other === START ? element("span", "The chapter's start")
        : link(puzzleHref(href, chapterId, other), byId.get(other)?.name ?? other));
      ul.append(li);
    }
    return ul;
  };
  const before = after.get(id) ?? [];
  const leads = [...after].filter(([, list]) => list.includes(id)).map(([other]) => other);
  const where = element("div", null, "pair");
  where.append(field("After", before.length ? links(before) : null, "Nothing it needs is given in this chapter."),
    field("Before", leads.length ? links(leads) : null,
      id === chart_.goal ? "It completes the chapter." : "Nothing in this chapter needs what it gives."));
  const solved = mapped?.puzzles.find((p) => p.id === id)?.solved;
  if (puzzle.event) return eventScreen(chapterId, chart_, puzzle, mapped, where, files, href);
  const role = id === chart_.goal ? "It completes the chapter."
    : solved === "always" ? "It is solved on every way through the chapter."
      : solved === "some" ? "It is optional: solved on some ways through the chapter, not all." : null;
  const again = puzzle.repeatable ? [element("p", "The player can solve it again and again, as long as what it needs is so.")] : [];
  const about = panel(null, null, ...(role ? [element("p", role)] : []), ...again, where,
    field("How the player solves it", puzzle.solved_by ? solvedWhere(files, puzzle.solved_by, href) : null,
      "Not said yet: the sentence the player says to solve it, once the room it happens in is laid out."));

  const told = (key, name) => field(name, text(puzzle[key]), `No ${name.toLowerCase()} yet.`);
  const design = panel("Design", null, ...pairs([told("obstacle", "Obstacle"), told("solution", "Solution"),
    told("clues", "Clues"), told("motivation", "Motivation"), told("outcome", "Outcome")]));
  const changes = panel("What it needs and changes", null,
    field("Needs", conditionTags(files, href, puzzle.needs), "Nothing."),
    field("Gives", conditionTags(files, href, puzzle.gives), "Nothing."),
    field("Takes", conditionTags(files, href, puzzle.takes), "Nothing."));
  return {
    workspace: [screenHead("Puzzle", puzzle.name), ...[about, design, changes].map((e) => shows(path, e))],
    crumbs: [[chapter ? chapterName(chapter) : chapterId, puzzleHref(href, chapterId)], [puzzle.name]],
  };
}

// An event's screen: that the game makes it happen by itself, when and how
// often, where it sits in its chapter's chart, and what it needs and changes.
function eventScreen(chapterId, chart_, event, mapped, where, files, href) {
  const chapter = chaptersById(files).get(chapterId);
  const path = `puzzles/${chapterId}.json`;
  const happens = mapped?.puzzles.find((p) => p.id === event.id)?.solved;
  const when = event.delay ? `${event.delay} seconds of play after what it needs is so` : "As soon as what it needs is so";
  const about = panel(null, null, element("p", "The game makes it happen by itself, whatever the player is doing."),
    ...(happens === "some" ? [element("p", "It happens on some ways through the chapter, not all.")] : []), where,
    ...pairs([field("When", element("p", when), ""), field("How often", element("p", event.repeat
      ? "Again each time what it needs is so again" : "Once"), "")]),
    field("What happens", text(event.description), "Not described yet."));
  const changes = panel("What it needs and changes", null,
    field("Needs", conditionTags(files, href, event.needs), "Nothing."),
    field("Gives", conditionTags(files, href, event.gives), "Nothing."),
    field("Takes", conditionTags(files, href, event.takes), "Nothing."));
  return {
    workspace: [screenHead("Event", event.name), ...[about, changes].map((e) => shows(path, e))],
    crumbs: [[chapter ? chapterName(chapter) : chapterId, puzzleHref(href, chapterId)], [event.name]],
  };
}

// A chapter's screen among the puzzles: what it sets out to do, and its chart.
function chartScreen(chapterId, chart_, mapped, files, href, map) {
  const chapter = chaptersById(files).get(chapterId);
  const path = `puzzles/${chapterId}.json`;
  const goal = chart_?.puzzles?.find((p) => p.id === chart_.goal);
  let completed = null;
  if (goal) {
    completed = element("p");
    completed.append(link(puzzleHref(href, chapterId, goal.id), goal.name));
  }
  const aims = element("div", null, "pair");
  aims.append(field("Goal", text(chapter.chapter.goal), "No goal yet."),
    field("Completed by", completed, "No puzzle completes it yet."));
  const head = screenHead(`Chapter ${chapter.number}`, chapter.chapter.title ?? chapter.chapter.id);
  const chapterLink = link(href("story", "chapters", chapterId), "Chapter →");
  const charted = chart_ && (stepsOf(chart_).length || chart_.start)
    ? chart(chapterId, chart_, mapped, files, href, map) : element("p", "No puzzles yet.", "none");
  return {
    workspace: [head, (chart_ ? shows(path, panel(null, null, aims)) : panel(null, null, aims)),
      (chart_ ? shows(path, panel("Chart", chapterLink, charted)) : panel("Chart", chapterLink, charted))],
    crumbs: [[chapterName(chapter)]],
  };
}

// A fact's screen: what it says, its kind, what it is about, and where it is in the puzzles.
function factScreen(id, files, href) {
  const path = `facts/${id}.json`;
  const fact = data(files, path);
  const about = Object.entries(fact.about ?? {}).map(([kind, other]) => {
    const folder = `${kind}s`;
    const p = element("p");
    p.append(link(thingHref(href, folder, other), nameOf(files, folder, other)));
    return p;
  })[0] ?? null;
  const kind = FACT_KINDS.find(([k]) => k === fact.kind);
  const what = element("div", null, "pair");
  what.append(field("Kind", kind ? element("p", kind[1].replace(/s$/, "")) : null, "No kind yet."),
    field("About", about, "Nothing in particular."));
  return {
    workspace: [screenHead("Fact", fact.name), shows(path, panel(null, null,
      field("Says", text(fact.says), "It says nothing yet."), what)), shows(path, usedIn(files, "facts", id, href))],
    crumbs: [["Facts"], [fact.name]],
  };
}

// The facts about one of the project's characters, places or items, as a panel of its screen.
function factsAbout(files, kind, id, href) {
  const ul = element("ul", null, "relations");
  for (const [path, file] of ofPart(files, "fact")) {
    if (file.data.about?.[kind] !== id) continue;
    const li = element("li");
    li.append(link(href("fact", factId(path)), file.data.name));
    const says = line(file.data.says);
    if (says) li.append(says);
    ul.append(li);
  }
  return panel("Facts about it", null, ul.children.length ? ul : element("p", "No facts about it yet.", "none"));
}

// What the timeline's pop-ups say of each kind of thing: how it comes, is
// needed and goes.
const TIMELINE_WORDS = {
  items: { already: "Already carried", startGives: "Given as the chapter begins", comes: "Found in",
    needed: "Used in", startTakes: "Taken away as the chapter begins", goes: "Gone after" },
  places: { already: "Already open", startGives: "Opens as the chapter begins", comes: "Opens with",
    needed: "Puzzles there", startTakes: "Closes as the chapter begins", goes: "Closes with" },
  characters: { already: "Already there", startGives: "Arrives as the chapter begins", comes: "Arrives with",
    needed: "Takes part in", startTakes: "Leaves as the chapter begins", goes: "Leaves with" },
  facts: { already: "Already true", startGives: "Becomes true as the chapter begins", comes: "Becomes true with",
    needed: "Needed by", startTakes: "Stops being true as the chapter begins", goes: "Stops being true with" },
  verbs: { already: "Already the player's", startGives: "The player gets it as the chapter begins", comes: "The player gets it with",
    needed: "Solves", startTakes: "The player loses it as the chapter begins", goes: "The player loses it with" },
  lying: { already: "Already lying there", startGives: "Put there as the chapter begins", comes: "Put there by",
    needed: "Needed there by", startTakes: "Gone as the chapter begins", goes: "Taken from there by" },
  positions: { already: "Already standing there", startGives: "There as the chapter begins", comes: "Comes there with",
    needed: "Needed there by", startTakes: "Gone as the chapter begins", goes: "Leaves with" },
  holds: { already: "Already carried", startGives: "Given as the chapter begins", comes: "Found in",
    needed: "Used in", startTakes: "Taken away as the chapter begins", goes: "Gone after" },
  has: { already: "Already theirs", startGives: "Theirs as the chapter begins", comes: "Theirs with",
    needed: "Solves", startTakes: "Lost as the chapter begins", goes: "Lost with" },
  playable: { already: "Already playable", startGives: "Playable as the chapter begins", comes: "Playable with",
    needed: "Played in", startTakes: "No longer playable as the chapter begins", goes: "No longer playable with" },
};

// The story's state over the chapters, as a timeline: a row for
// everything the player can have, a column for each chapter, and a bar
// where the player has it, starting or ending halfway through a chapter
// where it comes or goes during it. The bar is thick in a chapter whose
// puzzles need it, thin where the player only carries it along; striped
// where only some players have it (those who did something optional),
// and ringed in red where it is needed but only some players have it;
// outlined where it isn't known (a chapter after one with a problem
// isn't played). Hovering a bar says which puzzles bring it, need it and
// take it in that chapter; clicking it opens the thing's screen.
function overTheStory(puzzles, files, href) {
  const chapters = chaptersById(files);
  const columns = puzzles.chapters.filter((c) => chapters.has(c.chapter));
  const intro = element("p", "Everything the player can have, and in which chapters they have it: the items they "
    + "carry, the places they can go, the characters they can meet, the facts that are true, and the verbs they "
    + "can use. Hover over a bar "
    + "to see which puzzles bring it, need it and take it in that chapter; click it to open it.", "timeline-intro");
  if (!columns.length) return [intro, element("p", "No chapters yet.", "none")];
  const kindOf = ([kind, id]) => kind === "facts" ? data(files, `facts/${id}.json`).kind : null;
  const seen = new Map();
  for (const column of columns) for (const c of column.conditions) seen.set(`${c.kind}/${c.id}`, [c.kind, c.id]);
  const groups = [["Items the player carries", (c) => c[0] === "items"],
    ["Items lying around", (c) => c[0] === "lying"],
    ["Places the player can go", (c) => c[0] === "places"],
    ["Characters the player can meet", (c) => c[0] === "characters"],
    ["Where characters stand", (c) => c[0] === "positions"],
    ["Who the player can play", (c) => c[0] === "playable"],
    ...(several(files) ? [["Who carries what", (c) => c[0] === "holds"], ["Who can use which verb", (c) => c[0] === "has"]] : []),
    ["Facts that are true", (c) => c[0] === "facts"],
    ["Verbs the player can use", (c) => c[0] === "verbs"]];
  const factKind = (c) => {
    const fact = data(files, `facts/${c[1]}.json`);
    const kind = kindOf(c);
    const about = Object.entries(fact.about ?? {})[0];
    const of = about ? nameOf(files, `${about[0]}s`, about[1]) : null;
    if (kind === "mind") return of ? `${of}'s mind` : "a mind";
    if (kind === "state") return of ? `${of}'s state` : "a state";
    return kind ?? null;
  };

  const grid = element("div", null, "timeline");
  grid.style.setProperty("--chapters", columns.length);
  grid.append(element("div", null, "corner"));
  for (const column of columns) {
    const head = element("div", null, "chapter-head");
    head.append(link(href("state", column.chapter), chapterName(chapters.get(column.chapter))));
    grid.append(head);
  }
  for (const [name, inGroup] of groups) {
    const members = [...seen.values()].filter(inGroup)
      .sort((a, b) => nameOf(files, a[0], a[1]).localeCompare(nameOf(files, b[0], b[1])));
    if (!members.length) continue;
    grid.append(element("div", name, "timeline-group"));
    for (const condition of members) {
      const [kind, id] = condition;
      const label = element("div", null, "timeline-label");
      label.append(link(thingHref(href, kind, id), nameOf(files, kind, id)));
      if (kind === "facts" && factKind(condition)) label.append(element("small", factKind(condition)));
      grid.append(label);
      for (const column of columns) grid.append(lane(column, kind, id));
    }
  }
  const swatch = (className) => element("span", null, `swatch ${className}`);
  const legend = element("div", null, "timeline-legend");
  const entry = (className, text) => {
    const span = element("span");
    span.append(swatch(className), text);
    legend.append(span);
  };
  entry("thin", "The player has it");
  entry("thick", "Puzzles in that chapter need it");
  entry("thick some", "Only some players have it: those who did something optional");
  entry("thick some missing", "Needed, but only some players have it");
  if (columns.some((c) => c.conditions.some((x) => x.at_start === null)))
    entry("thick unknown", "Not known yet: a chapter before it has a problem");
  const board = panel(null, null, grid);
  board.classList.add("wide");
  return [intro, legend, board];

  // One thing's lane in one chapter.
  function lane(column, kind, id) {
    const cell = element("div", null, "lane");
    const c = column.conditions.find((x) => x.kind === kind && x.id === id);
    if (!c) return cell;
    const so = (how) => how === "always" || how === "some";
    const comes = c.start_gives || c.made_so_by.length > 0;
    const goes = c.start_takes || c.taken_by.length > 0;
    // Where it isn't known whether the player has it as the chapter begins, its bar is there, outlined.
    let from = so(c.at_start) || c.at_start === null ? 0 : comes ? 0.5 : null;
    let to = c.at_end === null ? (goes ? 0.5 : 1) : so(c.at_end) ? 1 : 0.5;
    if (from === null) return cell;
    if (from === 0.5 && to === 0.5) [from, to] = [0.25, 0.75];
    const solved = new Map(column.puzzles.map((p) => [p.id, p.solved]));
    const some = [c.at_start, c.at_end].includes("some");
    const missing = some && c.needed_by.some((p) => solved.get(p) !== "some");
    const bar = link(thingHref(href, kind, id));
    bar.className = ["bar", kind, c.needed_by.length ? "thick" : "thin", c.at_start === null ? "unknown" : some ? "some" : "",
      missing ? "missing" : ""].filter(Boolean).join(" ");
    bar.style.left = `${from * 100}%`;
    bar.style.width = `${(to - from) * 100}%`;
    bar.dataset.tip = JSON.stringify({ rows: stateTip(puzzles, column, c, files),
      note: !missing && some ? "Only some players have it." : c.at_start === null ? "Not known yet: a chapter before it has a problem." : null,
      warning: missing ? "Needed, but only some players have it." : null });
    cell.append(bar);
    return cell;
  }
}

// The whole game's puzzles: every chapter's chart, one after the other, in
// the story's order, each under its chapter's name and linking to it; what
// each receives from those before it is on its start.
function wholeGamePuzzles(map, files, href) {
  const charts = chartsOf(files);
  const bands = [...chaptersById(files).values()].map((chapter) => {
    const id = chapter.chapter.id;
    const chart_ = charts.get(id);
    const charted = chart_ && (stepsOf(chart_).length || chart_.start)
      ? chart(id, chart_, mapOf(map, id), files, href, map) : element("p", "No puzzles yet.", "none");
    const band = panel(chapterName(chapter), link(puzzleHref(href, id), "This chapter →"), charted);
    return chart_ ? shows(`puzzles/${id}.json`, band) : band;
  });
  return bands.length ? bands : [element("p", "No chapters yet: puzzles come chapter by chapter.", "none")];
}

// What a thing is, said in its kind's words, in one chapter of the map
// (`column`): where it comes from, what needs it, where it goes, as a
// tip's rows (tip.js).
function stateTip(map, column, c, files) {
  const chapters = chaptersById(files);
  const so = (how) => how === "always" || how === "some";
  const names = stepsOf(chartsOf(files).get(column.chapter));
  const named = (ids) => ids.map((p) => names.find((x) => x.id === p)?.name ?? p);
  const words = TIMELINE_WORDS[c.kind];
  const rows = [];
  if (so(c.at_start) && !c.start_gives) {
    const from = broughtBy(map, column, c);
    rows.push(!from && c.kind === "verbs" ? `${words.already} from the start of the game.`
      : `${words.already} since chapter ${from ? chapters.get(from.chapter)?.number ?? "?" : 1}.`);
  }
  if (c.start_gives) rows.push(`${words.startGives}.`);
  if (c.made_so_by.length) rows.push([words.comes, named(c.made_so_by)]);
  const arrives = c.start_gives || c.made_so_by.length > 0;
  rows.push(c.needed_by.length ? [words.needed, named(c.needed_by)]
    : arrives ? "Nothing in this chapter needs it." : "Nothing in this chapter needs it: it's just carried along.");
  if (c.start_takes) rows.push(`${words.startTakes}.`);
  if (c.taken_by.length) rows.push([words.goes, named(c.taken_by)]);
  return rows;
}

// The last chapter before `column` that made a thing so, from the map, or null.
function broughtBy(map, column, c) {
  for (let i = map.chapters.indexOf(column) - 1; i >= 0; i--) {
    const x = map.chapters[i].conditions.find((y) => y.kind === c.kind && y.id === c.id);
    if (x && (x.start_gives || x.made_so_by.length)) return map.chapters[i];
  }
  return null;
}

// The first chapter after `column` whose puzzles need a thing, from the map, or null.
function neededNext(map, column, c) {
  for (const later of map.chapters.slice(map.chapters.indexOf(column) + 1)) {
    const x = later.conditions.find((y) => y.kind === c.kind && y.id === c.id);
    if (x?.needed_by.length) return later;
    if (x && (x.start_takes || x.taken_by.length)) return null;
  }
  return null;
}

// A chapter's state, as the state's progression seen up close: a column
// for its beginning, one for each step of its chart (the chart's rows of
// puzzles, those on one row solved in any order) and one for its end; a
// row for each thing its puzzles need, bring or take, with a line where
// the player has it, from where it comes to where it goes, and a block at
// each step whose puzzles need it. An arrow on the left says which chapter
// before brought it, one on the right which chapter after needs it. What
// the chapter only carries along is folded away below.
function chapterState(chapterId, map, files, href) {
  const column = map.chapters.find((c) => c.chapter === chapterId);
  if (!column) return [element("p", "This chapter isn't known to the puzzles yet.", "none")];
  const chapters = chaptersById(files);
  const puzzles = new Map(stepsOf(chartsOf(files).get(chapterId)).map((p) => [p.id, p]));
  const rows = rowsOf(arrows(column));
  rows.delete(START);
  const steps = Math.max(0, ...rows.values());
  const n = steps + 2;   // the beginning, the steps, the end
  const so = (how) => how === "always" || how === "some";
  const at = (k) => (k + 0.5) / n;   // the middle of column k
  const intro = element("p", "What this chapter's puzzles need, bring and take, from its beginning, step by step "
    + "through its puzzles, to its end. Hover over a line to see which puzzles bring it, need it and take it; click it "
    + "to open it.", "timeline-intro");
  const unknown = !column.played
    ? [element("p", "Not known yet past its beginning: this chapter, or one before it, has a problem.", "notice")] : [];

  const grid = element("div", null, "timeline steps");
  grid.style.setProperty("--steps", n);
  grid.append(element("div", null, "corner"), element("div", null, "corner"));
  const solved = new Map(column.puzzles.map((p) => [p.id, p.solved]));
  for (let k = 0; k < n; k++) {
    const head = element("div", null, "step-head");
    const ids = [...rows].filter(([, r]) => r === k).map(([id]) => id);
    head.append(element("small", k === 0 ? "Beginning" : k === n - 1 ? "End"
      : `${k === 1 ? "First" : "Then"}${ids.length > 1 ? ", in any order" : ""}`));
    for (const id of ids) {
      const a = link(puzzleHref(href, chapterId, id), puzzles.get(id)?.name ?? id);
      if (column.puzzles.find((p) => p.id === id)?.goal) a.className = "goal";
      else if (["some", "never"].includes(solved.get(id))) a.className = "optional";
      head.append(a);
    }
    grid.append(head);
  }
  grid.append(element("div", null, "corner"));

  const touched = (c) => c.needed_by.length || c.made_so_by.length || c.taken_by.length || c.start_takes;
  const carried = column.conditions.filter((c) => !touched(c) && (so(c.at_start) || c.start_gives)
    && (several(files) || !["holds", "has"].includes(c.kind)));
  const groups = [["Items the player carries", "items"], ["Items lying around", "lying"], ["Places the player can go", "places"],
    ["Characters the player can meet", "characters"], ["Where characters stand", "positions"],
    ["Who the player can play", "playable"],
    ...(several(files) ? [["Who carries what", "holds"], ["Who can use which verb", "has"]] : []), ["Facts that are true", "facts"],
    ["Verbs the player can use", "verbs"]];
  const stepOf = (ids) => ids.map((p) => rows.get(p) ?? 1);
  for (const [name, kind] of groups) {
    const members = column.conditions.filter((c) => c.kind === kind && touched(c)).map((c) => {
      // Something the chapter takes away as it begins was there until then.
      const from = so(c.at_start) || c.start_gives || c.start_takes ? 0
        : c.made_so_by.length ? at(Math.min(...stepOf(c.made_so_by))) : null;
      const to = c.at_end === null ? 1 : so(c.at_end) ? 1
        : c.taken_by.length ? at(Math.max(...stepOf(c.taken_by))) : c.start_takes ? at(0) : 1;
      return { c, from, to };
    }).sort((a, b) => (a.from ?? 1) - (b.from ?? 1) || nameOf(files, kind, a.c.id).localeCompare(nameOf(files, kind, b.c.id)));
    if (!members.length) continue;
    grid.append(element("div", name, "timeline-group"));
    for (const { c, from, to } of members) {
      const label = element("div", null, "timeline-label");
      label.append(link(thingHref(href, kind, c.id), nameOf(files, kind, c.id)));
      grid.append(label);
      const before = broughtBy(map, column, c);
      const left = element("div", null, "step-from");
      if ((so(c.at_start) || c.start_takes) && !c.start_gives && before)
        left.append(link(href("state", before.chapter), `← chapter ${chapters.get(before.chapter)?.number ?? "?"}`));
      grid.append(left);
      const lane = element("div", null, "lane steps-lane");
      const tip = JSON.stringify({ rows: stateTip(map, column, c, files),
        note: [c.at_start, c.at_end].includes("some") ? "Only some players have it." : null });
      const some = [c.at_start, c.at_end].includes("some");
      const piece = (className, left_, width) => {
        const bar = link(thingHref(href, kind, c.id));
        bar.className = `bar ${kind} ${className}${some ? " some" : ""}${c.at_end === null ? " unknown" : ""}`;
        bar.style.left = `${left_ * 100}%`;
        bar.style.width = `${width * 100}%`;
        bar.dataset.tip = tip;
        lane.append(bar);
      };
      if (from !== null && to > from) piece("thin", from, to - from);
      for (const k of new Set(stepOf(c.needed_by))) piece("thick", (k + 0.2) / n, 0.6 / n);
      grid.append(lane);
      const right = element("div", null, "step-onward");
      const after = so(c.at_end) ? neededNext(map, column, c) : null;
      if (after) right.append(link(href("state", after.chapter), `→ chapter ${chapters.get(after.chapter)?.number ?? "?"}`));
      grid.append(right);
    }
  }

  const legend = element("div", null, "timeline-legend");
  const entry = (className, text) => {
    const span = element("span");
    if (className) span.append(element("span", null, `swatch ${className}`));
    span.append(text);
    legend.append(span);
  };
  entry("thin", "The player has it, from where a puzzle brings it to where one takes it");
  entry("thick", "A puzzle at this step needs it");
  entry("thick some", "Only some players have it: those who did something optional");
  entry(null, "← an earlier chapter brought it; → a later chapter needs it");
  const board = panel(null, null, grid);
  board.classList.add("wide");
  const parts = [...unknown, intro, legend, board];
  if (carried.length) {
    const words = { items: ["item", "items"], places: ["place", "places"], characters: ["character", "characters"],
      facts: ["fact", "facts"], verbs: ["verb", "verbs"], lying: ["item lying around", "items lying around"],
      positions: ["character standing", "characters standing"], holds: ["item carried", "items carried"],
      has: ["verb had", "verbs had"], playable: ["protagonist playable", "protagonists playable"] };
    const counts = Object.entries(words).map(([kind, [one, many]]) => {
      const count = carried.filter((c) => c.kind === kind).length;
      return count ? `${count} ${count === 1 ? one : many}` : null;
    }).filter(Boolean);
    const more = element("details", null, "carried");
    more.append(element("summary", `Also carried through this chapter, untouched: ${counts.join(", ")}`));
    const list = element("span", null, "tags");
    list.append(...carried.map((c) => tag(files, href, [c.kind, c.id], true)));
    more.append(list);
    parts.push(more);
  }
  return parts;
}

// The puzzles, at the whole game or at a chapter (the spine), and each
// puzzle on its own in its chapter's: #/projects/ID/puzzles[/all | /CHAPTER[/PUZZLE]].
const puzzles = {
  id: "puzzles",
  name: "Puzzles",
  group: "gameplay",
  parts: ["puzzles"],
  count: (files) => [...chartsOf(files).values()].reduce((n, chart) => n + (chart.puzzles?.length ?? 0), 0),
  show({ files, puzzles: map, at, href }) {
    const [scope = WHOLE, item] = at;
    const chapters = chaptersById(files);
    const chapter = chapters.get(scope);
    const top = spine("puzzles", chapter ? scope : WHOLE, files, href);
    if (!chapter) {
      const notice = scope !== WHOLE ? [element("p", `There is no chapter ${scope}.`, "notice")] : [];
      return { workspace: [top, ...notice, ...wholeGamePuzzles(map, files, href)], crumbs: [["Whole game"]] };
    }
    const chart_ = chartsOf(files).get(scope);
    const mapped = mapOf(map, scope);
    if (item && stepsOf(chart_).some((p) => p.id === item)) {
      const shown = puzzleScreen(scope, chart_, mapped, item, files, href);
      return { ...shown, workspace: [top, ...shown.workspace] };
    }
    const shown = chartScreen(scope, chart_, mapped, files, href, map);
    if (item) shown.workspace.unshift(element("p", `There is no puzzle ${item} in this chapter.`, "notice"));
    return { ...shown, workspace: [top, ...shown.workspace] };
  },
  changes({ path, before, after, files, href }) {
    const chapterId = path.replace(/^puzzles\//, "").replace(/\.json$/, "");
    const chapter = chaptersById(files).get(chapterId);
    const where = { section: `Puzzles · ${chapter ? chapterName(chapter) : chapterId}` };
    const old = new Map(stepsOf(before).map((p) => [p.id, p]));
    const now = new Map(stepsOf(after).map((p) => [p.id, p]));
    const entries = [];
    for (const [id, puzzle] of now) {
      const at = puzzleHref(href, chapterId, id);
      if (!old.has(id)) entries.push({ ...where, subject: puzzle.name, detail: "added", href: at });
      else {
        const detail = changed(old.get(id), puzzle, { name: "name", needs: "needs", gives: "gives", takes: "takes",
          obstacle: "obstacle", solution: "solution", clues: "clues", motivation: "motivation", outcome: "outcome",
          solved_by: "how it is solved", repeatable: "whether it can be solved again", description: "description",
          delay: "when it happens", repeat: "how often it happens" });
        if (detail) entries.push({ ...where, subject: puzzle.name, detail, href: at });
      }
    }
    for (const [id, puzzle] of old)
      if (!now.has(id)) entries.push({ ...where, subject: puzzle.name, detail: "removed", href: puzzleHref(href, chapterId) });
    const detail = changed(before, after, { start: "start", goal: "goal" });
    if (detail) entries.push({ ...where, subject: "The chart", detail, href: puzzleHref(href, chapterId) });
    return entries;
  },
};

// The rooms, at the whole game or at a chapter (the spine), at a moment of
// it: #/projects/ID/rooms[/all[/CHAPTER:MOMENT] | /CHAPTER[/begins|during|ends]].
const rooms = {
  id: "rooms",
  name: "Rooms",
  group: "gameplay",
  parts: ["room"],
  count: (files) => ofPart(files, "room").length,
  show({ files, puzzles: map, at, href }) {
    const [scope = WHOLE, moment] = at;
    const chapter = chaptersById(files).get(scope);
    const top = spine("rooms", chapter ? scope : WHOLE, files, href);
    const notice = !chapter && scope !== WHOLE ? [element("p", `There is no chapter ${scope}.`, "notice")] : [];
    return { workspace: [top, ...notice, ...roomsScreen(map, files, href, chapter ? scope : WHOLE, moment)],
      crumbs: [[chapter ? chapterName(chapter) : "Whole game"]] };
  },
  changes({ path, before, after, href }) {
    const id = roomId(path);
    const entry = { subject: (after ?? before)?.name ?? id, section: "Room" };
    if (!before) return [{ ...entry, detail: "added", href: roomHref(href, id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("rooms") }];
    const detail = changed(before, after, { name: "name", place: "place", description: "description", exits: "exits",
      layout: "layout", picture: "picture" });
    return detail ? [{ ...entry, detail, href: roomHref(href, id) }] : [];
  },
};

// The game's verbs over the whole game: each verb with its sentence, when
// the player has it, and how many puzzles each chapter solves with it, in
// a table; a last row counts the puzzles not yet said how they are solved, whose
// verb isn't known.
function gameVerbs(files, href) {
  const list = verbsOf(files);
  const intro = element("p", "What the player can do, besides walking, and how many puzzles each chapter solves with "
    + "it: a verb no puzzle uses, or one nearly every puzzle uses, shows at a glance.", "timeline-intro");
  if (!list.length) return [intro, element("p", "No verbs yet: what the player can do to what they see and carry.", "none")];
  const chapters = [...chaptersById(files).values()];
  const charts = chartsOf(files);
  const count = (chapterId, test) => (charts.get(chapterId)?.puzzles ?? []).filter(test).length;
  // What first gives each verb, said once above the table where it is the same for all.
  const given = list.map((verb) => verbFirstGiven(files, verb.id));
  const alike = given.every((g) => g === given[0]);
  const shared = alike ? [element("p", `Every verb is first given ${given[0].replace(/^As /, "as ")}.`, "verbs-given")] : [];
  const table = element("table", null, "verbs-table");
  const top = element("tr");
  top.append(element("th", ""), ...(alike ? [] : [element("th", "")]));
  const across = element("th", "Puzzles solved with it, chapter by chapter", "across");
  across.colSpan = chapters.length;
  top.append(across, element("th", ""));
  const head = element("tr");
  head.append(element("th", "Verb"), ...(alike ? [] : [element("th", "First given")]));
  for (const { chapter, number } of chapters) {
    const th = element("th", null, "chapter");
    th.append(link(href("verbs", chapter.id), `${number}`));
    th.title = `${number}. ${chapter.title ?? chapter.id}`;
    head.append(th);
  }
  head.append(element("th", "In all", "total"));
  table.append(top, head);
  const row = (first, second, counts) => {
    const tr = element("tr");
    tr.append(first, ...(alike ? [] : [second]));
    counts.forEach((n, i) => {
      const td = element("td", null, n ? "count" : "count none");
      if (n) {
        const dot = element("span", `${n}`, "dot");
        dot.style.setProperty("--n", Math.min(n, 6));
        td.append(dot);
        td.title = `${n} ${n === 1 ? "puzzle" : "puzzles"} in chapter ${chapters[i].number}`;
      }
      tr.append(td);
    });
    const total = counts.reduce((a, b) => a + b, 0);
    tr.append(element("td", total ? `${total}` : "none", total ? "total" : "total none"));
    table.append(tr);
  };
  list.forEach((verb, i) => {
    const name = element("td");
    name.append(link(href("verb", verb.id), sentenceOf(verb)));
    if (verb.description) {
      const about = element("small", verb.description);
      about.title = verb.description;
      name.append(about);
    }
    row(name, element("td", given[i]), chapters.map(({ chapter }) => count(chapter.id, (p) => p.solved_by?.verb === verb.id)));
  });
  const said = chapters.map(({ chapter }) => count(chapter.id, (p) => p.solved_by?.say));
  if (said.some(Boolean)) row(element("td", "Solved by saying something in a conversation", "none"), element("td"), said);
  const unplaced = chapters.map(({ chapter }) => count(chapter.id, (p) => !p.solved_by));
  if (unplaced.some(Boolean)) row(element("td", "Not yet said how they're solved", "none"), element("td"), unplaced);
  const board = shows("verbs.json", panel(null, null, ...shared, table));
  board.classList.add("wide");
  return [intro, board];
}

// A chapter's puzzles by the verb they are solved with, in the order the
// game shows its verbs, then those not yet said how they are solved; and the verbs
// the chapter doesn't use.
function chapterVerbs(chapterId, files, href) {
  const puzzles = chartsOf(files).get(chapterId)?.puzzles ?? [];
  if (!puzzles.length) return [element("p", "No puzzles in this chapter yet.", "none")];
  const group = (title, more, members) => {
    const ul = element("ul", null, "relations");
    for (const puzzle of members) {
      const li = element("li");
      li.append(link(puzzleHref(href, chapterId, puzzle.id), puzzle.name));
      if (puzzle.solved_by) li.append(solvedWhere(files, puzzle.solved_by));
      ul.append(li);
    }
    return panel(title, more, ul);
  };
  const out = [];
  const unused = [];
  for (const verb of verbsOf(files)) {
    const members = puzzles.filter((p) => p.solved_by?.verb === verb.id);
    if (members.length) out.push(group(sentenceOf(verb), link(href("verb", verb.id), "This verb →"), members));
    else unused.push(verb);
  }
  const known = new Set(verbsOf(files).map((v) => v.id));
  const strays = puzzles.filter((p) => p.solved_by?.verb && !known.has(p.solved_by.verb));
  if (strays.length) out.push(group("With a verb the game doesn't have", null, strays));
  const talked = puzzles.filter((p) => p.solved_by?.say);
  if (talked.length) out.push(group("By saying something in a conversation", null, talked));
  const unplaced = puzzles.filter((p) => !p.solved_by);
  if (unplaced.length) out.push(group("Not yet said how they're solved", null, unplaced));
  if (unused.length) {
    const p = element("p", "Not used in this chapter: ", "none");
    unused.forEach((verb, i) => p.append(...(i ? [", "] : []), link(href("verb", verb.id), verb.name)));
    out.push(p);
  }
  return out;
}

// A verb's screen: what it is for, its sentence and, for one that takes an
// item, in which order; what first gives it, and where it is in the puzzles.
function verbScreen(id, files, href) {
  const verb = verbsOf(files).find((v) => v.id === id);
  const about = element("div");
  const order = verb.order === "either" ? "Either order: the item, or the thing, first"
    : verb.order === "as said" ? "Only as the sentence says it" : null;
  about.append(field("What it's for", text(verb.description), "Not said yet."),
    field("The player's sentence", element("p", sentenceOf(verb)), ""),
    ...(verb.preposition ? [field("Using one thing with another", order ? element("p", order) : null, "Not said yet.")] : []),
    field("First given", element("p", verbFirstGiven(files, id)), ""));
  return {
    workspace: [screenHead("Verb", verb.name), shows("verbs.json", panel(null, null, about)), usedIn(files, "verbs", id, href)],
    crumbs: [[verb.name]],
  };
}

// The verbs, at the whole game or at a chapter (the spine): #/projects/ID/verbs[/all | /CHAPTER].
const verbs = {
  id: "verbs",
  name: "Verbs",
  group: "gameplay",
  parts: ["verbs"],
  count: (files) => verbsOf(files).length,
  show({ files, at, href }) {
    const [scope = WHOLE] = at;
    const chapter = chaptersById(files).get(scope);
    const top = spine("verbs", chapter ? scope : WHOLE, files, href);
    if (chapter) return { workspace: [top, screenHead(`Chapter ${chapter.number}`, chapter.chapter.title ?? scope),
      ...chapterVerbs(scope, files, href)], crumbs: [[chapterName(chapter)]] };
    const notice = scope !== WHOLE ? [element("p", `There is no chapter ${scope}.`, "notice")] : [];
    return { workspace: [top, ...notice, ...gameVerbs(files, href)], crumbs: [["Whole game"]] };
  },
  changes({ before, after, href }) {
    const list = (verbs_) => (Array.isArray(verbs_) ? verbs_ : []);
    const old = new Map(list(before).map((v) => [v.id, v]));
    const now = new Map(list(after).map((v) => [v.id, v]));
    const entries = [];
    for (const [id, verb] of now) {
      const detail = old.has(id) ? changed(old.get(id), verb,
        { name: "name", description: "what it's for", preposition: "preposition", order: "in which order" })
        : "added";
      if (detail) entries.push({ subject: verb.name, section: "Verb", detail, href: href("verb", id) });
    }
    for (const [id, verb] of old)
      if (!now.has(id)) entries.push({ subject: verb.name, section: "Verb", detail: "removed", href: href("verbs") });
    return entries;
  },
};

// The state of play: at the whole game, its progression over the chapters;
// at a chapter, what it begins with, changes and hands on:
// #/projects/ID/state[/all | /CHAPTER].
const state = {
  id: "state",
  name: "State",
  group: "gameplay",
  parts: ["fact"],
  show({ files, puzzles: map, at, href }) {
    const [scope = WHOLE] = at;
    const chapter = chaptersById(files).get(scope);
    const top = spine("state", chapter ? scope : WHOLE, files, href);
    if (chapter) return { workspace: [top, screenHead(`Chapter ${chapter.number}`, chapter.chapter.title ?? scope),
      ...chapterState(scope, map, files, href)], crumbs: [[chapterName(chapter)]] };
    const notice = scope !== WHOLE ? [element("p", `There is no chapter ${scope}.`, "notice")] : [];
    return { workspace: [top, ...notice, ...overTheStory(map, files, href)], crumbs: [["Whole game"]] };
  },
  changes({ path, before, after, href }) {
    const id = factId(path);
    const entry = { subject: (after ?? before)?.name ?? id, section: "Fact" };
    if (!before) return [{ ...entry, detail: "added", href: href("fact", id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("state") }];
    const detail = changed(before, after, { name: "name", says: "what it says", kind: "kind", about: "what it's about" });
    return detail ? [{ ...entry, detail, href: href("fact", id) }] : [];
  },
};

// A room's and a fact's screens, reached by their links, not listed in the
// rail: #/projects/ID/room/ROOM, #/projects/ID/fact/FACT.
const room = {
  id: "room",
  name: "Rooms",
  hidden: true,
  under: "rooms",
  parts: [],
  show({ files, at, href, asset }) {
    const [id] = at;
    if (roomsOf(files).has(id)) return roomScreen(id, files, href, asset);
    return { workspace: [element("p", `There is no room ${id}.`, "notice")] };
  },
};

// The game's rules of play (play.json): how it is played, all through it.
// Each rule is the director's; a rule not said yet is one the check asks
// for once the game needs it.
const RULES = [
  ["inventory", "What the protagonists hold", { each: "Each holds their own things, and hands them over where they meet",
    shared: "They hold everything in common, wherever each is" },
  "Not said yet: the check asks for it once the game has several protagonists."],
  ["clock", "Time during conversations and cutscenes", { runs: "It runs: what happens after a while can happen then",
    stops: "It stops until the player can act again" },
  "Not said yet: the check asks for it once something happens after a while."],
];

const play = {
  id: "play",
  name: "Rules",
  group: "gameplay",
  parts: ["play"],
  show({ files }) {
    const rules = data(files, "play.json");
    const fields = RULES.map(([key, label, words, none]) => field(label, rules[key] ? element("p", words[rules[key]]) : null, none));
    return { workspace: [screenHead(null, "Rules"), shows("play.json", panel(null, null, ...fields))],
      crumbs: [["Rules"]] };
  },
  changes({ before, after, href }) {
    const detail = changed(before, after, Object.fromEntries(RULES.map(([key, label]) => [key, label.toLowerCase()])));
    return detail ? [{ subject: "Rules", section: "Rules", detail, href: href("play") }] : [];
  },
};

// A verb's screen, reached by its links: #/projects/ID/verb/VERB.
const verb = {
  id: "verb",
  name: "Verbs",
  hidden: true,
  under: "verbs",
  parts: [],
  show({ files, at, href }) {
    const [id] = at;
    if (verbsOf(files).some((v) => v.id === id)) return verbScreen(id, files, href);
    return { workspace: [element("p", `There is no verb ${id}.`, "notice")] };
  },
};

const fact = {
  id: "fact",
  name: "Facts",
  hidden: true,
  under: "state",
  parts: [],
  show({ files, at, href }) {
    const [id] = at;
    if (files[`facts/${id}.json`]?.data) return factScreen(id, files, href);
    return { workspace: [element("p", `There is no fact ${id}.`, "notice")] };
  },
};

// Where one of the project's things is in the puzzles: what makes it so
// (a chapter's start, or a puzzle), what needs it and what takes it, as
// links: {gives, needs, takes}.
function inThePuzzles(files, kind, id, href) {
  const found = { gives: [], needs: [], takes: [] };
  const chapters = chaptersById(files);
  for (const [chapterId, chart_] of chartsOf(files)) {
    const chapter = chapters.get(chapterId);
    const named = chapter ? chapterName(chapter) : chapterId;
    const has = (changes) => (changes?.[kind] ?? []).some((entry) => (entry?.id ?? entry) === id);
    for (const change of ["gives", "takes"])
      if (has(chart_.start?.[change])) found[change].push(link(puzzleHref(href, chapterId), `The start of ${named}`));
    for (const puzzle of stepsOf(chart_))
      for (const change of ["gives", "needs", "takes"])
        if (has(puzzle[change]) || (change === "needs" && kind === "verbs" && puzzle.solved_by?.verb === id)) found[change].push(link(puzzleHref(href, chapterId, puzzle.id), `${puzzle.name} (${named})`));
  }
  return found;
}

// The puzzles' panel of a thing's screen: where it is in the puzzles.
function usedIn(files, kind, id, href) {
  const found = inThePuzzles(files, kind, id, href);
  const list = (links) => {
    if (!links.length) return null;
    const ul = element("ul", null, "links");
    for (const a of links) {
      const li = element("li");
      li.append(a);
      ul.append(li);
    }
    return ul;
  };
  return panel("In the puzzles", null, ...pairs([field("Made so by", list(found.gives), "Nothing yet."),
    field("Needed by", list(found.needs), "Nothing yet."), field("Taken by", list(found.takes), "Nothing.")]));
}

// The game's conversations (conversations/ID.json), by id, each with its path and content.
function conversationsOf(files) {
  return new Map(ofPart(files, "conversation").map(([path, file]) => [path.replace(/^conversations\//, "").replace(/\.json$/, ""),
    { path, conversation: file.data }]));
}

// Every choice of a conversation, from all its nodes.
function choicesOf(conversation) {
  return (conversation?.nodes ?? []).flatMap((node) => node.choices ?? []);
}

// The puzzles solved by saying a conversation's choices: Map(choice -> [{chapterId, puzzle}]).
function solvedBySaying(files, id) {
  const found = new Map();
  for (const chapterId of inChapterOrder(files))
    for (const puzzle of chartsOf(files).get(chapterId)?.puzzles ?? []) {
      const [conversation, choice] = (puzzle.solved_by?.say ?? "").split("/");
      if (conversation === id) found.set(choice, [...(found.get(choice) ?? []), { chapterId, puzzle }]);
    }
  return found;
}

// The conversations a character is in, as a panel of their screen.
function talksOf(files, id, href) {
  const ul = element("ul", null, "links");
  for (const [conversationId, { conversation }] of conversationsOf(files)) {
    if (!conversation.characters?.includes(id)) continue;
    const li = element("li");
    li.append(link(href("conversations", conversationId), conversation.name));
    ul.append(li);
  }
  return panel("Conversations", null, ul.children.length ? ul : element("p", "In no conversation yet.", "none"));
}

// What is said, line by line: each with who says it, and when it is said only the first time or when something is so.
function linesOf(files, lines, href) {
  const ul = element("ul", null, "lines");
  for (const line of lines ?? []) {
    const li = element("li");
    li.append(element("strong", line.by === "player" ? "The player" : nameOf(files, "characters", line.by)), ` ${line.text}`);
    if (line.first) li.append(element("small", "only the first time"));
    if (line.needs) {
      const when = element("small", "when ");
      when.append(conditionTags(files, href, line.needs));
      li.append(when);
    }
    ul.append(li);
  }
  return ul;
}

// A conversation's screen: who it is with and when it is held, then each of
// its nodes: what is said there, and the player's choices, each with its
// reply, when it is offered, where it leads and the puzzles it solves.
function conversationScreen(id, files, href) {
  const { path, conversation } = conversationsOf(files).get(id);
  const chapters = chaptersById(files);
  const solving = solvedBySaying(files, id);
  const nodes = new Map((conversation.nodes ?? []).map((node) => [node.id, node]));
  const withWhom = element("p");
  (conversation.characters ?? []).forEach((c, i) => withWhom.append(...(i ? [", "] : []), link(href("characters", c), nameOf(files, "characters", c))));
  const about = panel(null, null, field("Description", text(conversation.description), "No description yet."),
    ...pairs([field("With", withWhom, ""),
      field("Held when", conditionTags(files, href, conversation.held), "Whenever its characters are there.")]));
  const shown = [about];
  for (const node of conversation.nodes ?? []) {
    const choices = element("ul", null, "choices");
    for (const choice of node.choices ?? []) {
      const li = element("li");
      li.append(element("strong", `“${choice.say}”`));
      if (choice.menu) li.append(element("small", `listed as ${choice.menu}`));
      if (choice.reply?.length) li.append(linesOf(files, choice.reply, href));
      const notes = [];
      if (choice.once) notes.push("said once");
      if (choice.offered?.after?.length) notes.push(`after ${choice.offered.after.map((c) => `“${choicesOf(conversation).find((x) => x.id === c)?.say ?? c}”`).join(", ")}`);
      notes.push(choice.then === "end" ? "then the conversation ends" : choice.then === "back" ? "then back to where it came from"
        : choice.then ? `then on to ${choice.then}` : "then the same choices again");
      li.append(element("p", notes.join(" · "), "choice-notes"));
      if (choice.offered?.needs) {
        const when = element("p", "Offered when ", "choice-notes");
        when.append(conditionTags(files, href, choice.offered.needs));
        li.append(when);
      }
      for (const { chapterId, puzzle } of solving.get(choice.id) ?? []) {
        const solves = element("p", "Solves ", "choice-notes");
        const chapter = chapters.get(chapterId);
        solves.append(link(puzzleHref(href, chapterId, puzzle.id), puzzle.name), ` (${chapter ? chapterName(chapter) : chapterId})`);
        li.append(solves);
      }
      choices.append(li);
    }
    const parts = [];
    if (node.lines?.length) parts.push(linesOf(files, node.lines, href));
    if (choices.children.length) parts.push(choices);
    if (node.exhausted?.length) parts.push(field("When nothing is left to say", linesOf(files, node.exhausted, href), ""));
    shown.push(panel(node.id === conversation.opening ? `${node.id} · where it opens` : node.id, null,
      ...(parts.length ? parts : [element("p", "Nothing is said here yet.", "none")])));
  }
  if (!nodes.has(conversation.opening)) shown.push(element("p", `It opens at ${conversation.opening}, which isn't one of its nodes.`, "notice"));
  return {
    workspace: [screenHead("Conversation", conversation.name), ...shown.map((e) => shows(path, e))],
    crumbs: [[conversation.name]],
  };
}

// The game's conversations, each on a screen of its own: #/projects/ID/conversations[/CONVERSATION].
const conversations = {
  id: "conversations",
  name: "Conversations",
  group: "story",
  parts: ["conversation"],
  count: (files) => ofPart(files, "conversation").length,
  show({ files, at, href }) {
    const [id] = at;
    const all = conversationsOf(files);
    if (id && all.has(id)) return conversationScreen(id, files, href);
    const ul = element("ul", null, "relations");
    for (const [conversationId, { path, conversation }] of [...all].sort(([, a], [, b]) => a.conversation.name.localeCompare(b.conversation.name))) {
      const li = shows(path, element("li"));
      const solves = [...solvedBySaying(files, conversationId).values()].flat().length;
      li.append(link(href("conversations", conversationId), conversation.name),
        element("p", `With ${(conversation.characters ?? []).map((c) => nameOf(files, "characters", c)).join(", ")} · `
          + `${choicesOf(conversation).length} choices · ${solves ? `solves ${solves} ${solves === 1 ? "puzzle" : "puzzles"}` : "solves no puzzle"}`));
      ul.append(li);
    }
    const list = ul.children.length ? [ul] : [element("p", "No conversations yet.", "none")];
    if (id) return { workspace: [element("p", `There is no conversation ${id}.`, "notice"), ...list] };
    return { workspace: list };
  },
  changes({ path, before, after, href }) {
    const id = path.replace(/^conversations\//, "").replace(/\.json$/, "");
    const entry = { subject: (after ?? before)?.name ?? id, section: "Conversation" };
    if (!before) return [{ ...entry, detail: "added", href: href("conversations", id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("conversations") }];
    const detail = changed(before, after, { name: "name", description: "description", characters: "who it is with",
      held: "when it is held", opening: "where it opens", nodes: "what is said" });
    return detail ? [{ ...entry, detail, href: href("conversations", id) }] : [];
  },
};

// The game's items, by name, each on a screen of its own: #/projects/ID/items[/ITEM].
// The forms of the thing an item is (item.schema.json, form_of), from the
// first, which is no other's form, each followed by those that are forms of
// it: [id], just the item itself when it has no other forms.
function formsOf(files, id) {
  const of = new Map(ofPart(files, "item").map(([path, file]) => [itemId(path), file.data.form_of]));
  let first = id;
  const seen = new Set([id]);
  while (of.get(first) && of.has(of.get(first)) && !seen.has(of.get(first))) seen.add(first = of.get(first));
  const chain = [];
  const visit = (at) => {
    if (chain.includes(at)) return;
    chain.push(at);
    for (const [other, parent] of of) if (parent === at) visit(other);
  };
  visit(first);
  return chain;
}

const items = {
  id: "items",
  name: "Items",
  group: "story",
  parts: ["item"],
  count: (files) => ofPart(files, "item").length,
  show({ files, at, href, asset }) {
    const [item] = at;
    const all = ofPart(files, "item").sort(([, a], [, b]) => a.data.name.localeCompare(b.data.name));
    const found = all.find(([path]) => itemId(path) === item);
    if (found) {
      const [path, { data: it }] = found;
      const beside = element("div", null, "beside");
      const about = element("div");
      about.append(field("Description", text(it.description), "No description yet."));
      if (it.countable) about.append(element("p", "Held by number: puzzles give, take and need as many of it as they say."));
      const lies = [];
      for (const [roomId, { room }] of roomsOf(files)) {
        for (const spot of room.layout?.spots ?? []) {
          if (spot.item !== item) continue;
          const li = element("li");
          li.append(link(roomHref(href, roomId), `${spot.name}, in ${room.name}`),
            element("p", spot.later ? "Once a chapter's start or a puzzle puts it there" : "From the start"));
          lies.push(li);
        }
      }
      if (lies.length) {
        const ul = element("ul", null, "relations");
        ul.append(...lies);
        about.append(field("Lies at", ul, ""));
      }
      const chain = formsOf(files, item);
      if (chain.length > 1) {
        const forms = element("p", null, "forms");
        chain.forEach((id, i) => {
          if (i) forms.append(" → ");
          forms.append(id === item ? element("strong", nameOf(files, "items", id)) : link(href("items", id), nameOf(files, "items", id)));
        });
        about.append(field("Its forms", forms, ""));
      }
      beside.append(about, picture(it.picture, "No picture yet", asset, "square"));
      return {
        workspace: [screenHead("Item", it.name), shows(path, panel(null, null, beside)),
          shows(path, usedIn(files, "items", item, href)), shows(path, factsAbout(files, "item", item, href))],
        crumbs: [[it.name]],
      };
    }
    const grid = element("ul", null, "cards");
    for (const [path, file] of all) {
      const li = shows(path, element("li", null, "card"));
      const body = element("div", null, "card-text");
      const uses = Object.values(inThePuzzles(files, "items", itemId(path), href)).some((l) => l.length);
      body.append(element("strong", file.data.name), element("p", uses ? "in the puzzles" : "in no puzzle yet"));
      li.append(link(href("items", itemId(path)), thumb(file.data.picture, asset), body));
      grid.append(li);
    }
    const list = all.length ? [grid] : [element("p", "No items yet.", "none")];
    if (item) return { workspace: [element("p", `There is no item ${item}.`, "notice"), ...list] };
    return { workspace: list };
  },
  changes({ path, before, after, href }) {
    const id = itemId(path);
    const name = (after ?? before)?.name ?? id;
    const entry = { subject: name, section: "Item" };
    if (!before) return [{ ...entry, detail: "added", href: href("items", id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("items") }];
    const detail = changed(before, after, { name: "name", description: "description", form_of: "what it is a form of",
      countable: "whether it is held by number", picture: "picture" });
    return detail ? [{ ...entry, detail, href: href("items", id) }] : [];
  },
};

// The groups the rail lists the domains in, in order, by their ids: what
// the game tells, how it looks and sounds, and how it is played.
export const GROUPS = { story: "Story", art: "Art direction", gameplay: "Gameplay" };

export const DOMAINS = [overview, story, characters, conversations, places, items, visuals, puzzles, rooms, state, verbs, play,
  room, fact, verb];
