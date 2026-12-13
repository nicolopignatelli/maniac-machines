// SPDX-License-Identifier: GPL-3.0-or-later
// A project's domains, as the rail lists them: each shows the files of its
// places (server/home/schemas/) in the workspace, and the thing picked in
// it, if any, in the inspector.
//
// A domain is {id, name, places, count?(files), show(context), changes?(change)},
// where the context is {project, files, at, href(domain, ...parts)}, `at`
// being where in the domain the address points (its parts after the
// domain's: a thing, a tab...), and show returns {workspace: [elements],
// inspector?: element, crumbs?: [[text, href?], ...]}, the crumbs after the
// domain's. Elements showing a file carry its path in data-path, so a change
// can point them out.
//
// A change is {path, before, after, files, href}: a file's content before and
// after (undefined when it isn't there), and changes returns what the feed
// says of it: [{subject, section, detail?, href}], one entry per thing that
// changed: the thing (a character's name, a tab) and where it is (Character,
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
// from in full. A tab holds one panel, without a heading: the tab names it.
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

// A picture in the project. The API doesn't serve the project's files yet,
// so its frame shows where the picture is.
function picture(path, none) {
  const figure = element("figure", null, path ? "picture" : "picture missing");
  figure.append(path ? element("code", path) : element("span", none));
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

// The characters' ids are their files' names: characters/ID.json.
function characterId(path) {
  return path.replace(/^characters\//, "").replace(/\.json$/, "");
}

const overview = {
  id: "overview",
  name: "Overview",
  places: ["core"],
  show({ project, files, href }) {
    const core = data(files, "core.json");
    const story = data(files, "story.json");
    const characters = ofPlace(files, "character");

    const hero = shows("core.json", element("section", null, "hero"));
    const about = element("div", null, "about");
    const title = element("h1", core.title ?? project.id, core.title ? "title" : "title untitled");
    if (!core.title) title.append(element("small", "no title yet"));
    const feel = element("div", null, "pair");
    feel.append(field("Genre", text(core.genre), "No genre yet."), field("Tone", text(core.tone), "No tone yet."));
    about.append(title, field("Premise", text(core.premise), "No premise yet."), feel);
    hero.append(picture(core.cover, "No cover yet"), about);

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

// The arc a chapter advances, if it does: its character's, linked to them.
function arc(chapter, files, href) {
  if (!chapter.arc) return null;
  const name = data(files, `characters/${chapter.arc}.json`).name ?? chapter.arc;
  return link(href("characters", chapter.arc), `${name}'s arc`);
}

// A domain's tabs: [[id, name, badge?]], the one at `on` picked; the first
// is the domain's own address.
function tabs(list, on, address) {
  const nav = element("nav", null, "tabs");
  nav.append(...list.map(([id, name, badge], i) => {
    const a = link(address(i ? id : null), element("span", name));
    if (id === on) a.className = "on";
    if (badge) a.append(element("span", String(badge), "badge"));
    return a;
  }));
  return nav;
}

function outlineTab(story) {
  const stages = element("div", null, "stages");
  stages.append(...Object.entries(STAGES).map(([key, label]) =>
    field(label, text(story.outline?.[key]), `No ${label.toLowerCase()} yet.`)));
  return [shows("story.json", panel(null, null, stages))];
}

function worldTab(story) {
  const world = story.world ?? {};
  const beside = element("div", null, "beside");
  const about = element("div");
  const kind = element("div", null, "pair");
  kind.append(field("Type", text(world.type), "No type yet."), field("Time", text(world.time), "No time yet."));
  about.append(field("Description", text(world.description), "No description yet."), kind,
    field("Society", text(world.society), "No society yet."));
  beside.append(about, picture(world.image, "No picture yet"));

  const rules = element("ul", null, "rules");
  for (const rule of world.rules ?? []) {
    const li = element("li");
    li.append(element("strong", rule.name), text(rule.description) ?? element("p", "No description yet.", "none"),
      field("Impact", text(rule.impact), "No impact yet."));
    rules.append(li);
  }
  return [shows("story.json", panel(null, null, beside,
    field("Rules", rules.children.length ? rules : null, "No rules yet.")))];
}

function goalTab(story) {
  const stakes = element("div", null, "pair");
  stakes.append(field("Goal", text(story.goal), "No goal yet."),
    field("Conflict", text(story.conflict), "No conflict yet."));
  return [shows("story.json", panel(null, null, stakes))];
}

function chaptersTab(chapters, picked, files, href) {
  const list = element("ol", null, "chapters");
  for (const chapter of chapters) {
    const on = chapter === picked;
    const li = element("li", null, on ? "selected" : null);
    const head = element("div", null, "chapter-head");
    head.append(link(href("story", "chapters", on ? null : chapter.id),
      element("strong", chapter.title ?? chapter.id, chapter.title ? null : "untitled")));
    const where = element("span", null, "where");   // its stage, and the arc it advances
    const parts = [chapter.stage && STAGES[chapter.stage], arc(chapter, files, href)].filter(Boolean);
    parts.forEach((part, i) => where.append(...(i ? [" · ", part] : [part])));
    if (parts.length) head.append(where);
    li.append(head, text(chapter.synopsis) ?? element("p", "No synopsis yet.", "none"));
    list.append(li);
  }
  return [shows("chapters.json", panel(null, null,
    chapters.length ? list : element("p", "No chapters yet.", "none")))];
}

// The story: its foundation (story.json) in three tabs, its chapters
// (chapters.json) in a fourth: #/projects/ID/story[/TAB[/CHAPTER]].
const story = {
  id: "story",
  name: "Story",
  places: ["story", "chapters"],
  show({ files, at, href }) {
    const story = data(files, "story.json");
    const chapters = Array.isArray(files["chapters.json"]?.data) ? files["chapters.json"].data : [];
    const list = [["outline", "Outline"], ["world", "World"], ["goal", "Goal and conflict"],
      ["chapters", "Chapters", chapters.length]];
    const [tab, name] = list.find(([id]) => id === at[0]) ?? list[0];
    const head = tabs(list, tab, (id) => href("story", id));
    const crumbs = tab === "outline" ? [] : [[name, href("story", tab)]];

    if (tab === "outline") return { workspace: [head, ...outlineTab(story)], crumbs };
    if (tab === "world") return { workspace: [head, ...worldTab(story)], crumbs };
    if (tab === "goal") return { workspace: [head, ...goalTab(story)], crumbs };

    const picked = chapters.find((c) => c.id === at[1]);
    const workspace = [head, ...chaptersTab(chapters, picked, files, href)];
    if (!picked) return { workspace, crumbs: [[name]] };
    const inspector = shows("chapters.json", element("div"));
    inspector.append(
      element("h3", picked.title ?? picked.id),
      field("Start", text(picked.start), "No start yet."),
      field("Goal", text(picked.goal), "No goal yet."),
      field("End", text(picked.end), "No end yet."),
      field("Stage", picked.stage ? element("p", STAGES[picked.stage]) : null, "No stage yet."),
      field("Arc", arc(picked, files, href), "No arc."),
    );
    return { workspace, inspector, crumbs: [...crumbs, [picked.title ?? picked.id]] };
  },
  changes({ path, before, after, href }) {
    if (path === "chapters.json") return chapterChanges(before, after, href);
    const stages = Object.fromEntries(Object.entries(STAGES).map(([key, label]) => [key, label.toLowerCase()]));
    return [
      ["Outline", "outline", changed(before?.outline, after?.outline, stages)],
      ["World", "world", changed(before?.world, after?.world, { description: "description", image: "picture",
        type: "type", time: "time", society: "society", rules: "rules" })],
      ["Goal and conflict", "goal", changed(before, after, { goal: "goal", conflict: "conflict" })],
    ].filter(([, , detail]) => detail).map(([tab, id, detail]) => ({ subject: tab, section: "Story", detail, href: href("story", id) }));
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
      { title: "title", synopsis: "synopsis", start: "start", goal: "goal", end: "end", stage: "stage", arc: "arc" })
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

const characters = {
  id: "characters",
  name: "Characters",
  places: ["character"],
  count: (files) => ofPlace(files, "character").length,
  show({ files, at, href }) {
    const [item] = at;
    const all = ofPlace(files, "character");
    const grid = element("ul", null, "cards");
    for (const [path, file] of all) {
      const id = characterId(path);
      const li = shows(path, element("li", null, id === item ? "card selected" : "card"));
      const body = element("div", null, "card-text");
      body.append(element("strong", file.data.name));
      const description = line(file.data.description);
      if (description) body.append(description);
      li.append(link(href("characters", id === item ? null : id), element("i", null, "portrait"), body));
      grid.append(li);
    }
    const workspace = [all.length ? grid : element("p", "No characters yet.", "none")];

    const picked = all.find(([path]) => characterId(path) === item);
    if (!picked) return { workspace };
    const [path, { data: character }] = picked;
    const inspector = shows(path, element("div"));
    inspector.append(
      element("h3", character.name),
      field("Name", element("p", character.name)),
      field("Description", line(character.description), "No description yet."),
    );
    return { workspace, inspector, crumbs: [[character.name]] };
  },
  changes({ path, before, after, href }) {
    const id = characterId(path);
    const name = (after ?? before)?.name ?? id;
    const entry = { subject: name, section: "Character" };
    if (!before) return [{ ...entry, detail: "added", href: href("characters", id) }];
    if (!after) return [{ ...entry, detail: "removed", href: href("characters") }];
    const detail = changed(before, after, { name: "name", description: "description" });
    return detail ? [{ ...entry, detail, href: href("characters", id) }] : [];
  },
};

export const DOMAINS = [overview, story, characters];
