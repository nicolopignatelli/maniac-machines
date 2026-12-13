// SPDX-License-Identifier: GPL-3.0-or-later
// A project's domains, as the rail lists them: each shows the files of its
// places (server/home/schemas/) in the workspace, and the thing picked in
// it, if any, in the inspector.
//
// A domain is {id, name, places, path?, count?(files), show(context)}, where
// path is where its files are, shown with its name over the workspace, and
// the context is {project, files, item, href(domain, item)} and show returns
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
    const narrative = data(files, "narrative.json");
    const characters = ofPlace(files, "character");

    const hero = shows("core.json", element("section", null, "hero"));
    const about = element("div", null, "about");
    const title = element("h1", core.title ?? project.id, core.title ? "title" : "title untitled");
    if (!core.title) title.append(element("small", "no title yet"));
    about.append(title, field("Premise", text(core.premise), "No premise yet."));
    hero.append(picture(core.cover, "No cover yet"), about);

    const world = shows("narrative.json", panel("World", link(href("narrative"), "Narrative →"),
      text(narrative.world?.description) ?? element("p", "No world yet.", "none")));
    const goal = shows("narrative.json", panel("Goal", null,
      text(narrative.goal) ?? element("p", "No goal yet.", "none")));
    const cast = element("ul", null, "cast");
    for (const [path, file] of characters) {
      const li = shows(path, element("li"));
      li.append(link(href("characters", characterId(path)), element("i", null, "portrait"), element("span", file.data.name)));
      cast.append(li);
    }
    const castPanel = panel("Cast", link(href("characters"), "Characters →"),
      characters.length ? cast : element("p", "No characters yet.", "none"));

    const story = element("div", null, "column");
    story.append(world, goal);
    const glimpses = element("div", null, "glimpses");
    glimpses.append(story, castPanel);
    return { workspace: [hero, glimpses] };
  },
};

const narrative = {
  id: "narrative",
  name: "Narrative",
  places: ["narrative"],
  path: "narrative.json",
  show({ files }) {
    const narrative = data(files, "narrative.json");
    const beside = element("div", null, "beside");
    beside.append(
      text(narrative.world?.description) ?? element("p", "No description yet.", "none"),
      picture(narrative.world?.image, "No picture yet"),
    );
    const world = shows("narrative.json", panel("World", null, beside));
    const goal = shows("narrative.json", panel("Goal", null,
      text(narrative.goal) ?? element("p", "No goal yet.", "none")));
    return { workspace: [world, goal] };
  },
};

const characters = {
  id: "characters",
  name: "Characters",
  places: ["character"],
  path: "characters/",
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
      element("code", path, "path"),
      field("Name", element("p", character.name)),
      field("Description", line(character.description), "No description yet."),
    );
    return { workspace, inspector, crumb: character.name };
  },
};

export const DOMAINS = [overview, narrative, characters];
