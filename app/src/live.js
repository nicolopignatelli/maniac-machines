// SPDX-License-Identifier: GPL-3.0-or-later
// Following a scope of the server's live updates (server/docs/studio.md): its
// whole state first (again after a reconnection), then each change. The
// connection's state shows in the header.

const connection = document.getElementById("status");

function setStatus(state, text) {
  connection.dataset.state = state;
  connection.textContent = text;
}

// Calls handlers[name](data) for each event; onClosed() if the server turns
// the scope down (it doesn't exist, or no longer does). Returns how to stop.
export function follow(scope, handlers, onClosed = () => {}) {
  const source = new EventSource(`/api/events/${scope}`);
  source.addEventListener("open", () => setStatus("live", "Live"));
  source.addEventListener("error", () => {
    if (source.readyState === EventSource.CLOSED) {
      setStatus("closed", "Not live");
      onClosed();
    } else {
      setStatus("connecting", "Reconnecting…");
    }
  });
  for (const [name, handle] of Object.entries(handlers)) {
    source.addEventListener(name, (e) => handle(JSON.parse(e.data)));
  }
  return () => source.close();
}
