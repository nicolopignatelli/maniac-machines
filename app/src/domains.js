// SPDX-License-Identifier: GPL-3.0-or-later
// A project's domains, as the rail lists them: each shows the files of its
// places (server/home/schemas/) in the workspace, and each thing in them
// (a chapter, a character) on a screen of its own.
//
// A domain is {id, name, places, count?(files), sections?, show(context),
// changes?(change)}. Its sections, if it has them, are its parts the rail
// lists under it, [{id, name, count?(files), sections?}], nested as deep as it needs: the
// address of one is its id after its parents', and a part the address
// lacks picks the first of its level. The context is
// {project, files, at, href(domain, ...parts), asset(path)}, `at`
// being where in the domain the address points (its parts after the
// domain's: a section, a thing...), and show returns {workspace: [elements],
// crumbs?: [[text, href?], ...]}, the crumbs after the
// domain's; asset gives the address of one of the project's assets, or
// null if it isn't there. Elements showing a file carry its path in data-path, so a change
// can point them out.
//
// A change is {path, before, after, files, href}: a file's content before and
// after (undefined when it isn't there), and changes returns what the feed
// says of it: [{subject, section, detail?, href}], one entry per thing that
// changed: the thing (a character's name, a section) and where it is (Character,
// Story).

import { element, link } from "./dom.js";
import { rendered, renderedLine } from "./markdown.js";

// The files of a place, by path: [[path, file]].
function ofPlace(files, place) {
  return Object.entries(files)
    .filter(([, file]) => file.place === place && file.data)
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
function picture(path, none, asset) {
  const src = path ? asset(path) : null;
  const figure = element("figure", null, src ? "picture" : "picture missing");
  if (src) {
    const img = element("img");
    img.src = src;
    img.alt = "";
    figure.append(img);
    figure.dataset.asset = path;
  } else figure.append(path ? element("code", path) : element("span", none));
  return figure;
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
  places: ["core"],
  show({ project, files, href, asset }) {
    const core = data(files, "core.json");
    const story = data(files, "story.json");
    const characters = byRole(ofPlace(files, "character"));

    const hero = shows("core.json", element("section", null, "hero"));
    const about = element("div", null, "about");
    const title = element("h1", core.title ?? project.id, core.title ? "title" : "title untitled");
    if (!core.title) title.append(element("small", "no title yet"));
    const feel = element("div", null, "pair");
    feel.append(field("Genre", text(core.genre), "No genre yet."), field("Tone", text(core.tone), "No tone yet."));
    about.append(title, field("Premise", text(core.premise), "No premise yet."), feel);
    hero.append(picture(core.cover, "No cover yet", asset), about);

    const world = shows("story.json", panel("World", link(href("story", "world"), "Story →"),
      text(story.world?.description) ?? element("p", "No world yet.", "none")));
    const goal = shows("story.json", panel("Goal", link(href("story", "goal"), "Story →"),
      text(story.goal) ?? element("p", "No goal yet.", "none")));
    const cast = element("ul", null, "cast");
    for (const [path, file] of characters) {
      const li = shows(path, element("li"));
      li.append(link(href("characters", characterId(path)), element("i", null, "portrait"), element("span", file.data.name)));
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
  beside.append(about, picture(world.image, "No picture yet", asset));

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
      picture(chapter.picture, "No picture yet", asset));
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
  aside.append(shows("chapters.json", picture(chapter.picture, "No picture yet", asset)), frame);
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
  places: ["story", "chapters"],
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

// A character's screen: who they are, and the chapters that advance their character arc.
function characterScreen([path, { data: character }], files, href) {
  const id = characterId(path);
  const chapters = Array.isArray(files["chapters.json"]?.data) ? files["chapters.json"].data : [];
  const arcs = element("ul", null, "links");
  chapters.forEach((chapter, i) => {
    if (chapter.character_arc !== id) return;
    const li = element("li");
    li.append(link(href("story", "chapters", chapter.id), `${i + 1}. ${chapter.title ?? chapter.id}`));
    arcs.append(li);
  });
  const beside = element("div", null, "beside");
  const about = element("div");
  about.append(field("Role", character.role ? element("p", ROLE_NAMES[character.role]) : null, "No role yet."),
    field("Description", line(character.description), "No description yet."),
    field("Character arc", arcs.children.length ? arcs : null, "No chapter advances their arc yet."));
  beside.append(about, picture(null, "No portrait yet"));
  return { workspace: [screenHead("Character", character.name), shows(path, panel(null, null, beside))],
    crumbs: [[character.name]] };
}

const characters = {
  id: "characters",
  name: "Characters",
  places: ["character"],
  count: (files) => ofPlace(files, "character").length,
  show({ files, at, href }) {
    const [item] = at;
    const all = byRole(ofPlace(files, "character"));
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
        li.append(link(href("characters", characterId(path)), element("i", null, "portrait"), body));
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
    return characterScreen(found, files, href);
  },
  changes({ path, before, after, href }) {
    const id = characterId(path);
    const name = (after ?? before)?.name ?? id;
    const entry = { subject: name, section: "Character" };
    if (!before) return [{ ...entry, detail: "added", href: href("characters", id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("characters") }];
    const detail = changed(before, after, { name: "name", description: "description", role: "role" });
    return detail ? [{ ...entry, detail, href: href("characters", id) }] : [];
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
  places: ["visuals"],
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

export const DOMAINS = [overview, story, characters, visuals];
