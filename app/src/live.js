// SPDX-License-Identifier: GPL-3.0-or-later
// Following a scope of the server's live updates (server/docs/studio.md): its
// whole state first (again after a reconnection), then each change. Being
// live is the normal state and shows nothing; the bar says so only while
// the connection is lost.

const connection = document.getElementById("connection");

function trouble(text) {
  connection.textContent = text ?? "";
  connection.hidden = !text;
}

// Calls handlers[name](data) for each event; onClosed() if the server turns
// the scope down (it doesn't exist, or no longer does). Returns how to stop.
export function follow(scope, handlers, onClosed = () => {}) {
  const source = new EventSource(`/api/events/${scope}`);
  source.addEventListener("open", () => trouble(null));
  source.addEventListener("error", () => {
    if (source.readyState === EventSource.CLOSED) {
      // Turned down, not lost: what the page shows says why.
      trouble(null);
      onClosed();
    } else {
      trouble("Reconnecting to the Studio…");
    }
  });
  for (const [name, handle] of Object.entries(handlers)) {
    source.addEventListener(name, (e) => handle(JSON.parse(e.data)));
  }
  return () => {
    source.close();
    trouble(null);
  };
}
