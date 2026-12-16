// SPDX-License-Identifier: GPL-3.0-or-later
// A project's domains, as the rail lists them: each shows the files of its
// parts (server/home/schemas/) in the workspace, and each thing in them
// (a chapter, a character) on a screen of its own.
//
// A domain is {id, name, parts, count?(files), sections?, show(context),
// changes?(change)}. Its sections, if it has them, are what the rail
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
    field("End", text(chapter.end), "No end yet.")));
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
  name: "Story",
  parts: ["story", "chapters"],
  sections: [
    { id: "outline", name: "Outline" },
    { id: "world", name: "World" },
    { id: "goal", name: "Goal and conflict" },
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
      ["Goal and conflict", "goal", changed(before, after, { goal: "goal", conflict: "conflict" })],
    ].filter(([, , detail]) => detail).map(([name, id, detail]) => ({ subject: name, section: "Story", detail, href: href("story", id) }));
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
  if (stayed(old) !== stayed(now)) entries.push({ subject: "Chapters", section: "Story", detail: "reordered", href: href("story", "chapters") });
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
      shows(path, factsAbout(files, "character", id, href))],
    crumbs: [[character.name]],
  };
}

const characters = {
  id: "characters",
  name: "Characters",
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
      li.append(link(href("places", i), p.name));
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
      shows(path, usedIn(files, "places", id, href)), shows(path, factsAbout(files, "place", id, href))],
    crumbs: [...outer.map(([i, p]) => [p.name, href("places", i)]), [place.name]],
  };
}

// The game's places, each followed by those within it, as cards with
// their pictures: #/projects/ID/places[/PLACE].
const places = {
  id: "places",
  name: "Places",
  parts: ["place"],
  count: (files) => ofPart(files, "place").length,
  show({ files, at, href, asset }) {
    const [item] = at;
    const all = placesOf(files);
    if (item && all.has(item)) return placeScreen(item, all, files, href, asset);
    const grid = element("ul", null, "cards");
    for (const [id, path, place] of placesInOrder(all)) {
      const li = shows(path, element("li", null, "card"));
      const body = element("div", null, "card-text");
      body.append(element("strong", place.name));
      const outer = within(all, place);
      if (outer.length) body.append(element("p", `in ${outer.map(([, p]) => p.name).reverse().join(", ")}`));
      li.append(link(href("places", id), thumb(place.picture, asset), body));
      grid.append(li);
    }
    const list = all.size ? [grid] : [element("p", "No places yet.", "none")];
    if (item) return { workspace: [element("p", `There is no place ${item}.`, "notice"), ...list] };
    return { workspace: list };
  },
  changes({ path, before, after, href }) {
    const id = placeId(path);
    const name = (after ?? before)?.name ?? id;
    const entry = { subject: name, section: "Place" };
    if (!before) return [{ ...entry, detail: "added", href: href("places", id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("places") }];
    const detail = changed(before, after, { name: "name", description: "description", within: "where it is",
      senses: "senses", picture: "picture", gallery: "gallery" });
    return detail ? [{ ...entry, detail, href: href("places", id) }] : [];
  },
};

// The art direction (visuals.json): the direction, the palette with its key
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
  return [screenHead(null, "Art direction"), shows("visuals.json", panel(null, null,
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

// How the game looks: its sections in the rail, as deep as they go, the
// art direction first: #/projects/ID/visuals[/SECTION...].
const visuals = {
  id: "visuals",
  name: "Visuals",
  parts: ["visuals"],
  sections: [{ id: "direction", name: "Art direction" }, { id: "artwork", name: "Artwork" }],
  show({ files, at }) {
    const [section = "direction"] = at;
    const shown = { direction: artDirection, artwork }[section];
    if (!shown) return { workspace: [element("p", `There is no section ${section}.`, "notice")] };
    const name = this.sections.find((s) => s.id === section).name;
    return { workspace: shown(data(files, "visuals.json")), crumbs: [[name]] };
  },
  changes({ before, after, href }) {
    return [
      ["Art direction", "direction", changed(before, after, { direction: "direction", palette: "palette", influences: "influences" })],
      ["Artwork", "artwork", changed(before?.artwork, after?.artwork, { rendering: "rendering", detail: "detail" })],
    ].filter(([, , detail]) => detail).map(([name, id, detail]) => ({ subject: name, section: "Visuals", detail, href: href("visuals", id) }));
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
const KINDS = [["items", "Items held"], ["places", "Places open"], ["characters", "Characters there"], ["facts", "Facts"]];

// The kinds of facts (fact.schema.json), in the order they are shown.
const FACT_KINDS = [["knowledge", "Knowledge"], ["mind", "Minds"], ["state", "States"], ["event", "Events"]];

// The conditions a puzzle (or a start) needs, gives or takes: [[kind, id]].
function conditions(changes) {
  return KINDS.flatMap(([kind]) => (changes?.[kind] ?? []).map((id) => [kind, id]));
}

// The name of one of the project's things, by its kind and id, or its id if it has none.
function nameOf(files, kind, id) {
  return data(files, `${kind}/${id}.json`).name ?? id;
}

// The address of a thing's screen.
function thingHref(href, kind, id) {
  return kind === "facts" ? href("puzzles", "facts", id) : href(kind, id);
}

// A condition as a tag, a link to its thing if `linked`; a fact's tag says it in full when hovered.
function tag(files, href, [kind, id], linked) {
  const e = linked ? link(thingHref(href, kind, id), nameOf(files, kind, id)) : element("span", nameOf(files, kind, id));
  e.className = `tag ${kind}`;
  if (kind === "facts" && data(files, `facts/${id}.json`).says) e.title = data(files, `facts/${id}.json`).says;
  return e;
}

// The address of a puzzle's screen, in its chapter's: #/projects/ID/puzzles/chapters/CHAPTER/PUZZLE.
function puzzleHref(href, chapterId, id) {
  return href("puzzles", "chapters", chapterId, ...(id ? [id] : []));
}

// How the chart's puzzles follow from one another, as the map has it:
// each comes after those that give something it needs, and after the start
// (START, never a puzzle's id, which has no "_") if it needs nothing else
// but what the start gives: everything comes after the start, so it points
// only to what can be solved straight away.
const START = "_start";

function arrows(mapped) {
  return new Map((mapped?.puzzles ?? []).map((p) => [p.id, p.after.length ? p.after : p.start ? [START] : []]));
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

// A chapter's chart: its start on top, then its puzzles in rows, each
// below what it comes after, as far down as that puts it; in a row, under
// what they come after, as far as they can. The goal, the puzzle that
// completes the chapter, stands out; the puzzles solved on only some ways
// through the chapter are optional, and look it. An arrow that passes rows
// goes down the gap nearest its ends that no puzzle stands in.
const NODE = { width: 240, height: 88, column: 264, row: 128 };

function chart(chapterId, chart_, mapped, files, href) {
  const after = arrows(mapped);
  const puzzles = new Map((chart_.puzzles ?? []).map((p) => [p.id, p]));
  const solved = new Map((mapped?.puzzles ?? []).map((p) => [p.id, p.solved]));
  const rows = rowsOf(after);
  const count = Math.max(...rows.values()) + 1;
  const byRow = Array.from({ length: count }, () => []);
  [START, ...puzzles.keys()].forEach((id) => byRow[rows.get(id) ?? 1].push(id));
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
  start.append(element("small", "The chapter starts"), tags(chart_.start?.gives));
  box.append(start);
  for (const [id, puzzle] of puzzles) {
    const node = place(link(puzzleHref(href, chapterId, id)), id);
    const goal = id === chart_.goal;
    node.className = `node${goal ? " goal" : ""}${["some", "never"].includes(solved.get(id)) ? " optional" : ""}`;
    if (goal) node.append(element("small", "Completes the chapter"));
    node.append(element("strong", puzzle.name), tags(puzzle.needs));
    box.append(node);
  }
  const scroll = element("div", null, "chart-scroll");
  scroll.append(box);
  return scroll;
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
  const puzzle = chart_.puzzles.find((p) => p.id === id);
  const chapter = chaptersById(files).get(chapterId);
  const path = `puzzles/${chapterId}.json`;
  const after = arrows(mapped);
  const byId = new Map(chart_.puzzles.map((p) => [p.id, p]));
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
  const role = id === chart_.goal ? "It completes the chapter."
    : solved === "always" ? "It is solved on every way through the chapter."
      : solved === "some" ? "It is optional: solved on some ways through the chapter, not all." : null;
  const about = panel(null, null, ...(role ? [element("p", role)] : []), where);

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

// A chapter's screen among the puzzles: what it sets out to do, and its chart.
function chartScreen(chapterId, chart_, mapped, files, href) {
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
  const charted = chart_ && ((chart_.puzzles ?? []).length || chart_.start)
    ? chart(chapterId, chart_, mapped, files, href) : element("p", "No puzzles yet.", "none");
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
    p.append(link(href(folder, other), nameOf(files, folder, other)));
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
    li.append(link(href("puzzles", "facts", factId(path)), file.data.name));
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
  // The chapter, by its number, since which a thing so at `column`'s start has been so: the last one
  // before it that made it so.
  const since = (column, kind, id) => {
    const at = puzzles.chapters.indexOf(column);
    for (let i = at - 1; i >= 0; i--) {
      const c = puzzles.chapters[i].conditions.find((x) => x.kind === kind && x.id === id);
      if (c && (c.start_gives || c.made_so_by.length)) return chapters.get(puzzles.chapters[i].chapter)?.number ?? i + 1;
    }
    return chapters.get(puzzles.chapters[0].chapter)?.number ?? 1;
  };
  const columns = puzzles.chapters.filter((c) => chapters.has(c.chapter));
  const intro = element("p", "Everything the player can have, and in which chapters they have it: the items they "
    + "carry, the places they can go, the characters they can meet, and the facts that are true. Hover over a bar "
    + "to see which puzzles bring it, need it and take it in that chapter; click it to open it.", "timeline-intro");
  if (!columns.length) return [intro, element("p", "No chapters yet.", "none")];
  const kindOf = ([kind, id]) => kind === "facts" ? data(files, `facts/${id}.json`).kind : null;
  const seen = new Map();
  for (const column of columns) for (const c of column.conditions) seen.set(`${c.kind}/${c.id}`, [c.kind, c.id]);
  const groups = [["Items the player carries", (c) => c[0] === "items"],
    ["Places the player can go", (c) => c[0] === "places"],
    ["Characters the player can meet", (c) => c[0] === "characters"],
    ["Facts that are true", (c) => c[0] === "facts"]];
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
    head.append(link(puzzleHref(href, column.chapter), chapterName(chapters.get(column.chapter))));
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
    let from = so(c.at_start) ? 0 : comes ? 0.5 : null;
    let to = c.at_end === null ? (goes ? 0.5 : 1) : so(c.at_end) ? 1 : 0.5;
    if (from === null) return cell;
    if (from === 0.5 && to === 0.5) [from, to] = [0.25, 0.75];
    const names = chartsOf(files).get(column.chapter)?.puzzles ?? [];
    const named = (ids) => ids.map((p) => names.find((x) => x.id === p)?.name ?? p);
    const solved = new Map(column.puzzles.map((p) => [p.id, p.solved]));
    const some = [c.at_start, c.at_end].includes("some");
    const missing = some && c.needed_by.some((p) => solved.get(p) !== "some");
    const bar = link(thingHref(href, kind, id));
    bar.className = ["bar", kind, c.needed_by.length ? "thick" : "thin", c.at_start === null ? "unknown" : some ? "some" : "",
      missing ? "missing" : ""].filter(Boolean).join(" ");
    bar.style.left = `${from * 100}%`;
    bar.style.width = `${(to - from) * 100}%`;
    // Where it comes from, what it is for here, where it goes, in its kind's words.
    const words = TIMELINE_WORDS[kind];
    const rows = [];
    if (so(c.at_start) && !c.start_gives) rows.push(`${words.already} since chapter ${since(column, kind, id)}.`);
    if (c.start_gives) rows.push(`${words.startGives}.`);
    if (c.made_so_by.length) rows.push([words.comes, named(c.made_so_by)]);
    const arrives = c.start_gives || c.made_so_by.length > 0;
    rows.push(c.needed_by.length ? [words.needed, named(c.needed_by)]
      : arrives ? "Nothing in this chapter needs it." : "Nothing in this chapter needs it: it's just carried along.");
    if (c.start_takes) rows.push(`${words.startTakes}.`);
    if (c.taken_by.length) rows.push([words.goes, named(c.taken_by)]);
    bar.dataset.tip = JSON.stringify({ rows,
      note: !missing && some ? "Only some players have it." : c.at_start === null ? "Not known yet: a chapter before it has a problem." : null,
      warning: missing ? "Needed, but only some players have it." : null });
    cell.append(bar);
    return cell;
  }
}

// The game's puzzles: chapter by chapter, the chapters as cards, each on a
// screen of its own with its chart, and each puzzle on its own in its
// chapter's; the story's state over the chapters; and the facts, each on
// its own: #/projects/ID/puzzles[/chapters[/CHAPTER[/PUZZLE]] | /story | /facts/FACT].
const puzzles = {
  id: "puzzles",
  name: "Puzzles",
  parts: ["puzzles", "fact"],
  sections: [{ id: "chapters", name: "Chapters" }, { id: "story", name: "Over the story" }],
  count: (files) => [...chartsOf(files).values()].reduce((n, chart) => n + (chart.puzzles?.length ?? 0), 0),
  show({ files, puzzles: map, at, href }) {
    const [section, first, second] = at;
    if (section === "facts") {
      if (files[`facts/${first}.json`]?.data) return factScreen(first, files, href);
      return { workspace: [element("p", `There is no fact ${first}.`, "notice")] };
    }
    if (section === "story") return { workspace: overTheStory(map, files, href), crumbs: [["Over the story"]] };
    const charts = chartsOf(files);
    const chapters = chaptersById(files);
    if (chapters.has(first)) {
      const chart_ = charts.get(first);
      const mapped = mapOf(map, first);
      if (second && chart_?.puzzles?.some((p) => p.id === second))
        return puzzleScreen(first, chart_, mapped, second, files, href);
      const shown = chartScreen(first, chart_, mapped, files, href);
      if (second) shown.workspace.unshift(element("p", `There is no puzzle ${second} in this chapter.`, "notice"));
      return shown;
    }
    const grid = element("ul", null, "cards");
    for (const chapter of chapters.values()) {
      const chart_ = charts.get(chapter.chapter.id);
      const li = element("li", null, "card");
      if (chart_) shows(`puzzles/${chapter.chapter.id}.json`, li);
      const body = element("div", null, "card-text");
      body.append(element("strong", chapterName(chapter)));
      const goal = line(chapter.chapter.goal);
      if (goal) body.append(goal);
      const count = chart_?.puzzles?.length ?? 0;
      body.append(element("p", count ? `${count} ${count === 1 ? "puzzle" : "puzzles"}` : "No puzzles yet."));
      li.append(link(puzzleHref(href, chapter.chapter.id), body));
      grid.append(li);
    }
    const list = grid.children.length ? [grid] : [element("p", "No chapters yet: puzzles come chapter by chapter.", "none")];
    if (first) return { workspace: [element("p", `There is no chapter ${first}.`, "notice"), ...list] };
    return { workspace: list };
  },
  changes({ path, before, after, files, href }) {
    if (path.startsWith("facts/")) {
      const id = factId(path);
      const entry = { subject: (after ?? before)?.name ?? id, section: "Fact" };
      if (!before) return [{ ...entry, detail: "added", href: href("puzzles", "facts", id) }];
      if (!after) return [{ ...entry, detail: "removed", href: href("puzzles", "story") }];
      const detail = changed(before, after, { name: "name", says: "what it says", kind: "kind", about: "what it's about" });
      return detail ? [{ ...entry, detail, href: href("puzzles", "facts", id) }] : [];
    }
    const chapterId = path.replace(/^puzzles\//, "").replace(/\.json$/, "");
    const chapter = chaptersById(files).get(chapterId);
    const where = { section: `Puzzles · ${chapter ? chapterName(chapter) : chapterId}` };
    const old = new Map((before?.puzzles ?? []).map((p) => [p.id, p]));
    const now = new Map((after?.puzzles ?? []).map((p) => [p.id, p]));
    const entries = [];
    for (const [id, puzzle] of now) {
      const at = puzzleHref(href, chapterId, id);
      if (!old.has(id)) entries.push({ ...where, subject: puzzle.name, detail: "added", href: at });
      else {
        const detail = changed(old.get(id), puzzle, { name: "name", needs: "needs", gives: "gives", takes: "takes",
          obstacle: "obstacle", solution: "solution", clues: "clues", motivation: "motivation", outcome: "outcome" });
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

// Where one of the project's things is in the puzzles: what makes it so
// (a chapter's start, or a puzzle), what needs it and what takes it, as
// links: {gives, needs, takes}.
function inThePuzzles(files, kind, id, href) {
  const found = { gives: [], needs: [], takes: [] };
  const chapters = chaptersById(files);
  for (const [chapterId, chart_] of chartsOf(files)) {
    const chapter = chapters.get(chapterId);
    const named = chapter ? chapterName(chapter) : chapterId;
    const has = (changes) => (changes?.[kind] ?? []).includes(id);
    for (const change of ["gives", "takes"])
      if (has(chart_.start?.[change])) found[change].push(link(puzzleHref(href, chapterId), `The start of ${named}`));
    for (const puzzle of chart_.puzzles ?? [])
      for (const change of ["gives", "needs", "takes"])
        if (has(puzzle[change])) found[change].push(link(puzzleHref(href, chapterId, puzzle.id), `${puzzle.name} (${named})`));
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

// The game's items, by name, each on a screen of its own: #/projects/ID/items[/ITEM].
const items = {
  id: "items",
  name: "Items",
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
    const detail = changed(before, after, { name: "name", description: "description", picture: "picture" });
    return detail ? [{ ...entry, detail, href: href("items", id) }] : [];
  },
};

export const DOMAINS = [overview, story, visuals, characters, places, items, puzzles];
