/* Maniac Machines - Script Creation Utility for Maniac Machines
 * Copyright (C) 2026 the Maniac Machines contributors
 *
 * This program is free software: you can redistribute it and/or modify
 * it under the terms of the GNU General Public License as published by
 * the Free Software Foundation, either version 3 of the License, or
 * (at your option) any later version.
 *
 * This program is distributed in the hope that it will be useful,
 * but WITHOUT ANY WARRANTY; without even the implied warranty of
 * MERCHANTABILITY or FITNESS FOR A PARTICULAR PURPOSE.  See the
 * GNU General Public License for more details.
 *
 * You should have received a copy of the GNU General Public License
 * along with this program.  If not, see <https://www.gnu.org/licenses/>.
 *
 * SPDX-License-Identifier: GPL-3.0-or-later
 */

// The bridge's socket: one client at a time, command lines in, JSON lines out.

#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <sys/socket.h>
#include <unistd.h>

#include "scumm/agent_bridge/agent_bridge.h"
#include "scumm/agent_bridge/bridge_json.h"
#include "scumm/scumm.h"

namespace Scumm {

void AgentBridge::acceptClient(int timeoutMs) {
	if (_clientFd >= 0)
		return;
	struct pollfd p = { _listenFd, POLLIN, 0 };
	if (poll(&p, 1, timeoutMs) <= 0)
		return;
	int fd = accept(_listenFd, nullptr, nullptr);
	if (fd < 0)
		return;
	fcntl(fd, F_SETFL, fcntl(fd, F_GETFL) & ~O_NONBLOCK);
#ifdef SO_NOSIGPIPE
	int one = 1;
	setsockopt(fd, SOL_SOCKET, SO_NOSIGPIPE, &one, sizeof(one));
#endif
	_clientFd = fd;
	_inBuf.clear();
	JsonWriter w;
	send(w.beginObject().field("event", "hello").field("protocol", (int)kBridgeProtocol)
		.field("game", Common::String(_vm->_game.gameid)).field("mode", _stepped ? "stepped" : "realtime")
		.field("frame", _frame).endObject().str());
}

void AgentBridge::dropClient() {
	if (_clientFd >= 0)
		close(_clientFd);
	_clientFd = -1;
	_inBuf.clear();
	_pending = kPendingNone;
}

void AgentBridge::send(const Common::String &json) {
	if (_clientFd < 0)
		return;
	Common::String line = json + "\n";
	const char *p = line.c_str();
	size_t left = line.size();
	while (left > 0) {
#ifdef MSG_NOSIGNAL
		ssize_t n = ::send(_clientFd, p, left, MSG_NOSIGNAL);
#else
		ssize_t n = ::send(_clientFd, p, left, 0);
#endif
		if (n < 0) {
			if (errno == EINTR)
				continue;
			dropClient();
			return;
		}
		p += n;
		left -= n;
	}
}

void AgentBridge::reply(const JsonWriter &fields) {
	// {"ok":true,"frame":N, ...the fields...}
	const Common::String &obj = fields.str();
	Common::String inner(obj.c_str() + 1, obj.size() - 2);
	JsonWriter head;
	head.beginObject().field("ok", true).field("frame", _frame);
	Common::String line(head.str());
	if (!inner.empty())
		line += "," + inner;
	send(line + "}");
}

void AgentBridge::reply() {
	JsonWriter w;
	reply(w.beginObject().endObject());
}

void AgentBridge::replyError(const Common::String &msg) {
	JsonWriter w;
	send(w.beginObject().field("ok", false).field("frame", _frame).field("error", msg).endObject().str());
}

void AgentBridge::pushEvent(JsonWriter &event) {
	if (_events.size() >= 2000)
		_events.remove_at(0);
	_events.push_back(event.str());
}

bool AgentBridge::readCommands(int timeoutMs) {
	if (_clientFd < 0)
		return false;
	struct pollfd p = { _clientFd, POLLIN, 0 };
	if (poll(&p, 1, timeoutMs) > 0) {
		char buf[4096];
		ssize_t n = recv(_clientFd, buf, sizeof(buf), 0);
		if (n <= 0) {
			dropClient();
			return false;
		}
		_inBuf += Common::String(buf, n);
	}
	bool any = false;
	// Execute complete lines until one of them starts a pending operation.
	while (_pending == kPendingNone && _clientFd >= 0) {
		size_t nl = _inBuf.find('\n');
		if (nl == Common::String::npos)
			break;
		Common::String line(_inBuf.c_str(), nl);
		_inBuf.erase(0, nl + 1);
		line.trim();
		if (line.empty())
			continue;
		any = true;
		execute(line);
	}
	return any;
}

} // End of namespace Scumm
