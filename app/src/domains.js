// SPDX-License-Identifier: GPL-3.0-or-later
// A project's domains, as the rail lists them: each shows the files of its
// places (server/home/schemas/) in the workspace, and the thing picked in
// it, if any, in the inspector.
//
// A domain is {id, name, places, count?(files), show(context)}, where the
// context is {project, files, item, href(domain, item)} and show returns
// {workspace: [elements], inspector?: element, crumb?: text}. Elements
// showing a file carry its path in data-path, so a change can point them out.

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

// A panel of the workspace, with a link to where it comes from in full.
function panel(heading, more, ...content) {
  const section = element("section", null, "panel");
  const h3 = element("h3", heading);
  if (more) h3.append(more);
  section.append(h3, ...content);
  return section;
}

// A picture in the project. The API doesn't serve the project's files yet,
// so its frame shows where the picture is.
function picture(path, none) {
  const figure = element("figure", null, path ? "picture" : "picture missing");
  figure.append(path ? element("code", path) : element("span", none));
  return figure;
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

    const world = shows("story.json", panel("World", link(href("story"), "Story →"),
      text(story.world?.description) ?? element("p", "No world yet.", "none")));
    const goal = shows("story.json", panel("Goal", null,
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

// What a chapter advances: a stage, or a character's arc (linked).
function advances(chapter, files, href) {
  const { stage, arc } = chapter.advances ?? {};
  if (stage) return element("span", STAGES[stage]);
  if (!arc) return null;
  const name = data(files, `characters/${arc}.json`).name ?? arc;
  return link(href("characters", arc), `${name}'s arc`);
}

const story = {
  id: "story",
  name: "Story",
  places: ["story", "chapters"],
  show({ files, item, href }) {
    const story = data(files, "story.json");

    const stages = element("div", null, "stages");
    stages.append(...Object.entries(STAGES).map(([key, label]) =>
      field(label, text(story.outline?.[key]), "Not yet.")));
    const outline = shows("story.json", panel("Outline", null,
      story.outline && Object.keys(story.outline).length ? stages : element("p", "No outline yet.", "none")));

    const beside = element("div", null, "beside");
    beside.append(
      text(story.world?.description) ?? element("p", "No description yet.", "none"),
      picture(story.world?.image, "No picture yet"),
    );
    const world = shows("story.json", panel("World", null, beside));

    const stakes = element("div", null, "pair");
    stakes.append(field("Goal", text(story.goal), "No goal yet."),
      field("Conflict", text(story.conflict), "No conflict yet."));
    const goal = shows("story.json", panel("Goal and conflict", null, stakes));

    const chapters = Array.isArray(files["chapters.json"]?.data) ? files["chapters.json"].data : [];
    const list = element("ol", null, "chapters");
    for (const chapter of chapters) {
      const li = element("li", null, chapter.id === item ? "selected" : null);
      const what = advances(chapter, files, href);
      const a = link(href("story", chapter.id === item ? null : chapter.id),
        element("strong", chapter.title ?? chapter.id, chapter.title ? null : "untitled"));
      li.append(a);
      if (what) {
        const span = element("span", null, "advances");
        span.append(what);
        li.append(span);
      }
      list.append(li);
    }
    const chaptersPanel = shows("chapters.json", panel("Chapters", null,
      chapters.length ? list : element("p", "No chapters yet.", "none")));

    const workspace = [outline, world, goal, chaptersPanel];
    const picked = chapters.find((c) => c.id === item);
    if (!picked) return { workspace };
    const inspector = shows("chapters.json", element("div"));
    inspector.append(
      element("h3", picked.title ?? picked.id),
      field("Start", text(picked.start), "No start yet."),
      field("Goal", text(picked.goal), "No goal yet."),
      field("End", text(picked.end), "No end yet."),
      field("Advances", advances(picked, files, href), "Nothing yet."),
    );
    return { workspace, inspector, crumb: picked.title ?? picked.id };
  },
};

const characters = {
  id: "characters",
  name: "Characters",
  places: ["character"],
  count: (files) => ofPlace(files, "character").length,
  show({ files, item, href }) {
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
    return { workspace, inspector, crumb: character.name };
  },
};

export const DOMAINS = [overview, story, characters];
