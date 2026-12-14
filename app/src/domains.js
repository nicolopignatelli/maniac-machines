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
// {project, files, at, href(domain, ...parts), asset(path), assetFiles(path)}, `at`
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
// Its shape, if its schema fixes one, frames it: "upright" (3:4) or
// "wide" (16:9).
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
      shows(path, panel("Study", null, ...studied))],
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
function placeScreen(id, places, href, asset) {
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
      shows(path, panel("Gallery", null, pictures.children.length ? pictures : element("p", "No pictures yet.", "none")))],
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
    if (item && all.has(item)) return placeScreen(item, all, href, asset);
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

export const DOMAINS = [overview, story, characters, places, visuals];
