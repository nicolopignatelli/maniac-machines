// SPDX-License-Identifier: GPL-3.0-or-later
// What an element says of itself when hovered, in a small box beside the
// pointer. Its data-tip is JSON: {title?, rows: [ROW, ...], note?,
// warning?}: a title if it needs one, then its rows, each a label with its
// values one under another ([label, [value, ...]]) or a sentence of its
// own, then a note, or a warning in the problem's colour.

import { element } from "./dom.js";

const box = element("div", null, "tip");
box.hidden = true;
document.body.append(box);

function show(tip) {
  const rows = element("dl");
  for (const row of tip.rows ?? []) {
    if (typeof row === "string") {
      rows.append(element("dd", row, "sentence"));
      continue;
    }
    const [label, values] = row;
    const dd = element("dd");
    dd.append(...values.map((v) => element("span", v)));
    rows.append(element("dt", label), dd);
  }
  box.replaceChildren(...(tip.title ? [element("strong", tip.title)] : []), ...(rows.children.length ? [rows] : []),
    ...(tip.note ? [element("p", tip.note)] : []), ...(tip.warning ? [element("p", tip.warning, "warning")] : []));
}

document.addEventListener("mouseover", (event) => {
  const target = event.target.closest?.("[data-tip]");
  if (!target) {
    box.hidden = true;
    return;
  }
  show(JSON.parse(target.dataset.tip));
  box.hidden = false;
});

document.addEventListener("mousemove", (event) => {
  if (box.hidden) return;
  const x = Math.min(event.clientX + 14, window.innerWidth - box.offsetWidth - 8);
  const y = event.clientY + 18 + box.offsetHeight > window.innerHeight ? event.clientY - box.offsetHeight - 12 : event.clientY + 18;
  box.style.left = `${x}px`;
  box.style.top = `${y}px`;
});
