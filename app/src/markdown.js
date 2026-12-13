// SPDX-License-Identifier: GPL-3.0-or-later
// The text in a project's files is Markdown, rendered by markdown-it
// (vendored: see ../README.md), with any HTML in it shown as text and only
// safe links kept. Without markdown-it, the text shows as it is.

const markdown = await import("./vendor/markdown-it.mjs").then(
  ({ default: markdownit }) => {
    const md = markdownit({ linkify: true });
    // Links out of the Studio open beside it, never in its place.
    const linkOpen = md.renderer.rules.link_open
      ?? ((tokens, i, options, env, self) => self.renderToken(tokens, i, options));
    md.renderer.rules.link_open = (tokens, i, options, env, self) => {
      if (/^https?:/i.test(tokens[i].attrGet("href") ?? "")) {
        tokens[i].attrSet("target", "_blank");
        tokens[i].attrSet("rel", "noopener noreferrer");
      }
      return linkOpen(tokens, i, options, env, self);
    };
    return md;
  },
  (error) => {
    console.error("markdown-it isn't there: run app/tools/bootstrap", error);
    return null;
  },
);

// Markdown text as a block of elements.
export function rendered(text) {
  const div = document.createElement("div");
  div.className = "text";
  if (markdown) {
    div.innerHTML = markdown.render(text);   // safe: markdown-it escapes HTML, drops unsafe links
  } else {
    div.classList.add("plain");
    div.textContent = text;
  }
  return div;
}

// A line of Markdown text (a one-line description), with no paragraph.
export function renderedLine(text) {
  const span = document.createElement("span");
  if (markdown) {
    span.innerHTML = markdown.renderInline(text);   // safe, as above
  } else {
    span.textContent = text;
  }
  return span;
}
