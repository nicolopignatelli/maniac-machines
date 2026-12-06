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

// The bridge talks to the outside world through POSIX sockets and stdio,
// which ScummVM normally forbids in engine code.
#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include <errno.h>
#include <fcntl.h>
#include <poll.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

#include "common/events.h"
#include "common/keyboard.h"
#include "common/log.h"
#include "common/system.h"
#include "common/textconsole.h"
#include "graphics/paletteman.h"
#include "graphics/surface.h"

#include "scumm/actor.h"
#include "scumm/agent_bridge.h"
#include "scumm/gfx.h"
#include "scumm/object.h"
#include "scumm/resource.h"
#include "scumm/scumm.h"
#include "scumm/script.h"
#include "scumm/verbs.h"

namespace Scumm {

static AgentBridge *s_activeBridge = nullptr;

static bool agentErrorHandler(const char *msg) {
	if (s_activeBridge)
		s_activeBridge->onFatalError(msg);
	return false; // not handled: let error() terminate the process
}

// Engine warnings (a script did something the engine let pass) become
// events, so an agent sees them without reading the engine log. Those from
// before the bridge exists wait for it.
static Common::Array<Common::String> *s_earlyWarnings = nullptr;

static void agentLogWatcher(LogMessageType::Type type, int level, uint32 debugChannel, const char *message) {
	if (type != LogMessageType::kWarning)
		return;
	if (s_activeBridge) {
		s_activeBridge->onWarning(message);
	} else {
		if (!s_earlyWarnings)
			s_earlyWarnings = new Common::Array<Common::String>();
		if (s_earlyWarnings->size() < 100)
			s_earlyWarnings->push_back(message);
	}
}

void AgentBridge::installHandlersFromEnvironment() {
	const char *path = getenv("SCUMM_AGENT_SOCKET");
	if (!path || !*path)
		return;
	Common::setErrorHandler(agentErrorHandler);
	Common::setLogWatcher(agentLogWatcher);
}

// ---------------------------------------------------------------------------
// Small helpers

static Common::String jsonEscape(const Common::String &s) {
	Common::String out;
	for (uint i = 0; i < s.size(); i++) {
		byte c = (byte)s[i];
		switch (c) {
		case '"':  out += "\\\""; break;
		case '\\': out += "\\\\"; break;
		case '\n': out += "\\n"; break;
		case '\r': out += "\\r"; break;
		case '\t': out += "\\t"; break;
		default:
			if (c < 0x20 || c >= 0x7F)
				out += Common::String::format("\\u%04x", c);
			else
				out += (char)c;
		}
	}
	return out;
}

static Common::String jstr(const Common::String &s) {
	return "\"" + jsonEscape(s) + "\"";
}

/** Turn a SCUMM message (with 0xFF/0xFE escape codes) into plain text. */
static Common::String scummTextToPlain(const byte *msg) {
	Common::String out;
	if (!msg)
		return out;
	while (*msg) {
		byte c = *msg++;
		if (c == 0xFF || c == 0xFE) {
			byte code = *msg;
			if (!code)
				break;
			msg++;
			switch (code) {
			case 1: // newline
				out += ' ';
				break;
			case 4: case 5: case 6: case 7: // %i %v %n %s: unexpanded, 16-bit argument
			case 9: case 12: case 13: case 14: // 16-bit argument
				for (int i = 0; i < 2 && *msg; i++) msg++;
				break;
			case 10: // sound: 14 bytes of arguments
				for (int i = 0; i < 14 && *msg; i++) msg++;
				break;
			default:
				break;
			}
			continue;
		}
		if (c >= 0x20 && c < 0x7F)
			out += (char)c;
	}
	return out;
}

static Common::Array<Common::String> tokenize(const Common::String &line) {
	Common::Array<Common::String> toks;
	Common::String cur;
	bool quoted = false;
	for (uint i = 0; i < line.size(); i++) {
		char c = line[i];
		if (c == '"') {
			quoted = !quoted;
		} else if (!quoted && (c == ' ' || c == '\t')) {
			if (!cur.empty()) {
				toks.push_back(cur);
				cur.clear();
			}
		} else {
			cur += c;
		}
	}
	if (!cur.empty())
		toks.push_back(cur);
	return toks;
}

static bool parseInt(const Common::String &s, int &out) {
	if (s.empty())
		return false;
	char *end = nullptr;
	long v = strtol(s.c_str(), &end, 0);
	if (!end || *end)
		return false;
	out = (int)v;
	return true;
}

// ---------------------------------------------------------------------------
// Minimal PNG writer (RGB, stored deflate blocks, no external libraries)

static uint32 crcTable[256];
static bool crcTableReady = false;

static uint32 crc32Update(uint32 crc, const byte *buf, size_t len) {
	if (!crcTableReady) {
		for (uint32 n = 0; n < 256; n++) {
			uint32 c = n;
			for (int k = 0; k < 8; k++)
				c = (c & 1) ? (0xEDB88320U ^ (c >> 1)) : (c >> 1);
			crcTable[n] = c;
		}
		crcTableReady = true;
	}
	crc ^= 0xFFFFFFFFU;
	for (size_t i = 0; i < len; i++)
		crc = crcTable[(crc ^ buf[i]) & 0xFF] ^ (crc >> 8);
	return crc ^ 0xFFFFFFFFU;
}

static void putBE32(Common::Array<byte> &v, uint32 x) {
	v.push_back((x >> 24) & 0xFF);
	v.push_back((x >> 16) & 0xFF);
	v.push_back((x >> 8) & 0xFF);
	v.push_back(x & 0xFF);
}

static void writeChunk(FILE *f, const char *type, const Common::Array<byte> &data) {
	Common::Array<byte> head;
	putBE32(head, data.size());
	fwrite(head.data(), 1, 4, f);
	Common::Array<byte> body;
	for (int i = 0; i < 4; i++)
		body.push_back((byte)type[i]);
	for (uint i = 0; i < data.size(); i++)
		body.push_back(data[i]);
	fwrite(body.data(), 1, body.size(), f);
	Common::Array<byte> crc;
	putBE32(crc, crc32Update(0, body.data(), body.size()));
	fwrite(crc.data(), 1, 4, f);
}

static bool writeRgbPng(const char *path, int w, int h, const Common::Array<byte> &rgb) {
	FILE *f = fopen(path, "wb");
	if (!f)
		return false;
	static const byte sig[8] = { 0x89, 'P', 'N', 'G', '\r', '\n', 0x1A, '\n' };
	fwrite(sig, 1, 8, f);

	Common::Array<byte> ihdr;
	putBE32(ihdr, w);
	putBE32(ihdr, h);
	ihdr.push_back(8);  // bit depth
	ihdr.push_back(2);  // color type: RGB
	ihdr.push_back(0);
	ihdr.push_back(0);
	ihdr.push_back(0);
	writeChunk(f, "IHDR", ihdr);

	// Raw scanlines, each prefixed by filter type 0.
	Common::Array<byte> raw;
	raw.reserve((w * 3 + 1) * h);
	for (int y = 0; y < h; y++) {
		raw.push_back(0);
		for (int x = 0; x < w * 3; x++)
			raw.push_back(rgb[y * w * 3 + x]);
	}

	// zlib stream made of stored (uncompressed) deflate blocks.
	Common::Array<byte> z;
	z.push_back(0x78);
	z.push_back(0x01);
	uint32 a = 1, b = 0;
	size_t pos = 0;
	do {
		size_t n = MIN<size_t>(65535, raw.size() - pos);
		bool last = (pos + n == raw.size());
		z.push_back(last ? 1 : 0);
		z.push_back(n & 0xFF);
		z.push_back((n >> 8) & 0xFF);
		z.push_back(~n & 0xFF);
		z.push_back((~n >> 8) & 0xFF);
		for (size_t i = 0; i < n; i++) {
			byte c = raw[pos + i];
			z.push_back(c);
			a = (a + c) % 65521;
			b = (b + a) % 65521;
		}
		pos += n;
	} while (pos < raw.size());
	putBE32(z, (b << 16) | a);
	writeChunk(f, "IDAT", z);
	writeChunk(f, "IEND", Common::Array<byte>());
	bool ok = !ferror(f);
	fclose(f);
	return ok;
}

// ---------------------------------------------------------------------------
// Construction

AgentBridge *AgentBridge::createFromEnvironment(ScummEngine *vm) {
	const char *path = getenv("SCUMM_AGENT_SOCKET");
	if (!path || !*path)
		return nullptr;

	struct sockaddr_un addr;
	memset(&addr, 0, sizeof(addr));
	addr.sun_family = AF_UNIX;
	if (strlen(path) >= sizeof(addr.sun_path)) {
		warning("agent bridge: socket path too long (max %d): %s", (int)sizeof(addr.sun_path) - 1, path);
		return nullptr;
	}
	strncpy(addr.sun_path, path, sizeof(addr.sun_path) - 1);

	int fd = socket(AF_UNIX, SOCK_STREAM, 0);
	if (fd < 0) {
		warning("agent bridge: socket() failed: %s", strerror(errno));
		return nullptr;
	}
	unlink(path);
	if (bind(fd, (struct sockaddr *)&addr, sizeof(addr)) < 0 || listen(fd, 1) < 0) {
		warning("agent bridge: cannot listen on %s: %s", path, strerror(errno));
		close(fd);
		return nullptr;
	}
	fcntl(fd, F_SETFL, fcntl(fd, F_GETFL) | O_NONBLOCK);

	const char *start = getenv("SCUMM_AGENT_START");
	bool stepped = !(start && !strcmp(start, "realtime"));

	fprintf(stderr, "agent bridge: listening on %s (%s)\n", path, stepped ? "stepped" : "realtime");
	return new AgentBridge(vm, fd, path, stepped);
}

AgentBridge::AgentBridge(ScummEngine *vm, int listenFd, const Common::String &path, bool stepped)
	: _vm(vm), _listenFd(listenFd), _clientFd(-1), _path(path), _stepped(stepped), _frame(0),
	  _pending(kPendingNone), _budget(0), _idleStreak(0), _idleNeeded(2) {
	s_activeBridge = this;
	Common::setErrorHandler(agentErrorHandler);
	Common::setLogWatcher(agentLogWatcher);
	if (s_earlyWarnings) {
		for (uint i = 0; i < s_earlyWarnings->size(); i++)
			onWarning((*s_earlyWarnings)[i].c_str());
		delete s_earlyWarnings;
		s_earlyWarnings = nullptr;
	}
	// Record what each actor draw puts on screen (Actor::_drawTrace), so the
	// bridge can tell what is visible where.
	_vm->_traceDraws = true;
}

AgentBridge::~AgentBridge() {
	if (s_activeBridge == this) {
		s_activeBridge = nullptr;
		Common::setLogWatcher(nullptr);
	}
	if (_clientFd >= 0)
		close(_clientFd);
	if (_listenFd >= 0)
		close(_listenFd);
	unlink(_path.c_str());
}

// ---------------------------------------------------------------------------
// Socket plumbing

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
	send(Common::String::format("{\"event\":\"hello\",\"protocol\":%d,\"game\":%s,\"mode\":%s,\"frame\":%u}",
		(int)kBridgeProtocol, jstr(_vm->_game.gameid).c_str(), _stepped ? "\"stepped\"" : "\"realtime\"", _frame));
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

void AgentBridge::reply(const Common::String &body) {
	Common::String json = Common::String::format("{\"ok\":true,\"frame\":%u", _frame);
	if (!body.empty())
		json += "," + body;
	json += "}";
	send(json);
}

void AgentBridge::replyError(const Common::String &msg) {
	send(Common::String::format("{\"ok\":false,\"frame\":%u,\"error\":%s}", _frame, jstr(msg).c_str()));
}

void AgentBridge::pushEvent(const Common::String &json) {
	if (_events.size() >= 2000)
		_events.remove_at(0);
	_events.push_back(json);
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

// ---------------------------------------------------------------------------
// Frame loop integration

void AgentBridge::frameBoundary() {
	for (;;) {
		acceptClient(0);

		if (_pending == kPendingStep) {
			if (_budget > 0) {
				_budget--;
				letFrameRun();
				return;
			}
			_pending = kPendingNone;
			reply("");
		} else if (_pending == kPendingIdle) {
			_idleStreak = isIdle() ? _idleStreak + 1 : 0;
			if (_idleStreak >= _idleNeeded) {
				_pending = kPendingNone;
				reply("\"idle\":true");
			} else if (_budget <= 0) {
				_pending = kPendingNone;
				reply("\"idle\":false");
			} else {
				_budget--;
				letFrameRun();
				return;
			}
		}

		bool waitForInput = _stepped;
		if (_clientFd < 0) {
			if (!waitForInput) {
				letFrameRun();
				return;
			}
			acceptClient(10);
		} else {
			readCommands(waitForInput ? 10 : 0);
		}

		if (_pending != kPendingNone)
			continue;
		if (!_stepped || _vm->shouldQuit()) {
			letFrameRun();
			return;
		}
		// Stepped and nothing to do: keep the window responsive.
		_vm->parseEvents();
		g_system->updateScreen();
	}
}

void AgentBridge::letFrameRun() {
	if (!_inputQueue.empty()) {
		const Common::Array<Common::Event> &action = _inputQueue.front();
		for (uint i = 0; i < action.size(); i++) {
			if (action[i].type == Common::EVENT_MOUSEMOVE)
				g_system->warpMouse(action[i].mouse.x, action[i].mouse.y);
			g_system->getEventManager()->pushEvent(action[i]);
		}
		_inputQueue.remove_at(0);
	}
	_frame++;
}

void AgentBridge::queueAction(const Common::Array<Common::Event> &events) {
	_inputQueue.push_back(events);
}

Actor *AgentBridge::ego() const {
	if (_vm->VAR_EGO == 0xFF)
		return nullptr;
	int id = _vm->_scummVars[_vm->VAR_EGO];
	if (id <= 0 || id >= _vm->_numActors)
		return nullptr;
	return _vm->_actors[id];
}

bool AgentBridge::isIdle() const {
	if (!_inputQueue.empty())
		return false;
	if (_vm->vm.cutSceneStackPointer > 0)
		return false;
	if (_vm->_userPut <= 0)
		return false;
	if (_vm->_haveMsg)
		return false;
	if (_vm->_sentenceNum > 0)
		return false;
	Actor *a = ego();
	if (a && a->_moving)
		return false;
	return true;
}

// ---------------------------------------------------------------------------
// Engine hooks

void AgentBridge::onTalk(int actor, const byte *text) {
	Common::String name;
	if (actor > 0 && actor < _vm->_numActors)
		name = scummTextToPlain(_vm->_actors[actor]->getActorName());
	pushEvent(Common::String::format("{\"type\":\"talk\",\"frame\":%u,\"actor\":%d,\"actor_name\":%s,\"text\":%s}",
		_frame, actor == 0xFF ? -1 : actor, jstr(name).c_str(), jstr(scummTextToPlain(text)).c_str()));
}

// Text drawn straight onto the screen (printText and friends): it stays until
// something redraws that part of the screen, unlike speech.
void AgentBridge::onPrint(int slot, const byte *text) {
	pushEvent(Common::String::format("{\"type\":\"print\",\"frame\":%u,\"slot\":%d,\"text\":%s}",
		_frame, slot, jstr(scummTextToPlain(text)).c_str()));
}

void AgentBridge::onRoomEntered(int room) {
	pushEvent(Common::String::format("{\"type\":\"room\",\"frame\":%u,\"room\":%d}", _frame, room));
}

void AgentBridge::onWarning(const char *msg) {
	pushEvent(Common::String::format("{\"type\":\"warning\",\"frame\":%u,\"text\":%s}", _frame, jstr(msg).c_str()));
}

void AgentBridge::onFatalError(const char *msg) {
	fprintf(stderr, "agent bridge: fatal engine error: %s\n", msg);
	Common::String json = Common::String::format("{\"event\":\"fatal\",\"frame\":%u,\"error\":%s}", _frame, jstr(msg).c_str());
	if (_pending != kPendingNone) {
		_pending = kPendingNone;
		send(Common::String::format("{\"ok\":false,\"frame\":%u,\"error\":%s,\"fatal\":true}", _frame, jstr(msg).c_str()));
	}
	send(json);
}

// ---------------------------------------------------------------------------
// State inspection

Common::String AgentBridge::objectName(int obj) const {
	const byte *name = _vm->getObjOrActorName(obj);
	return scummTextToPlain(name);
}

// ---------------------------------------------------------------------------
// What is on screen
//
// The picture is composed by the engine: the room background with the objects
// drawn into it, the actors drawn over that in the order the engine draws
// them (each clipped by its mask plane), and, for SCUMM v6 and older, the text
// surface composited on top of everything. The bridge reads each layer from
// the engine: actors from their last costume draw (Actor::_drawTrace), text
// from the text surface, objects from their state and image rectangle.

bool AgentBridge::actorDrawn(const Actor *a) const {
	return a && a->isInCurrentRoom() && a->_visible && a->_costume && a->_drawTrace.sequence;
}

const Common::Array<int16> &AgentBridge::textMask() const {
	// The colour of the text at each screen pixel, -1 where there is none.
	// The screen only changes between frames, so build it once per frame.
	if (_textMaskFrame == _frame && _textMask.size() == (uint)(_vm->_screenWidth * _vm->_screenHeight))
		return _textMask;
	const int w = _vm->_screenWidth, h = _vm->_screenHeight;
	_textMask.resize(w * h);
	for (int i = 0; i < w * h; i++)
		_textMask[i] = -1;

	// Talk and other text on the text surface, composited over the picture
	// (SCUMM v6 and older).
	const Graphics::Surface &t = _vm->_textSurface;
	const int m = _vm->_textSurfaceMultiplier;
	if (t.getPixels() && _vm->_game.version < 7)
		for (int sy = 0; sy < h; sy++)
			for (int sx = 0; sx < w; sx++) {
				const int ty = sy - _vm->_screenTop;
				if (ty < 0 || sx * m >= t.w || ty * m >= t.h)
					continue;
				const byte c = *(const byte *)t.getBasePtr(sx * m, ty * m);
				if (c != CHARSET_MASK_TRANSPARENCY)
					_textMask[sy * w + sx] = c;
			}

	// Text drawn into the room picture: there while the pixels a character
	// wrote still hold the colour it wrote.
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	for (uint i = 0; i < _vm->_textGlyphTrace.size(); i++) {
		const ScummEngine::TextGlyphTrace &g = _vm->_textGlyphTrace[i];
		for (int y = 0; y < g.h; y++)
			for (int x = 0; x < g.w; x++) {
				const int16 c = g.pixels[y * g.w + x];
				const int sx = g.x + x - vs.xstart, ry = g.y + y, sy = ry + vs.topline;
				if (c < 0 || sx < 0 || sx >= w || ry < 0 || ry >= vs.h || sy >= h)
					continue;
				if (*vs.getPixels(sx, ry) == c && _textMask[sy * w + sx] < 0)
					_textMask[sy * w + sx] = c;
			}
	}
	_textMaskFrame = _frame;
	return _textMask;
}

bool AgentBridge::textAt(int sx, int sy) const {
	if (sx < 0 || sy < 0 || sx >= _vm->_screenWidth || sy >= _vm->_screenHeight)
		return false;
	return textMask()[sy * _vm->_screenWidth + sx] >= 0;
}

bool AgentBridge::actorCovers(const Actor *a, int sx, int sy) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	const CostumeDrawTrace &t = a->_drawTrace;
	return t.covers(sx + vs.xstart - t.originX, sy - vs.topline);
}

const Actor *AgentBridge::actorAt(int sx, int sy, Common::Array<int> *tints, uint32 above) const {
	const Actor *top = nullptr;
	for (int i = 1; i < _vm->_numActors; i++) {
		const Actor *a = _vm->_actors[i];
		if (!actorDrawn(a) || a->_drawTrace.sequence <= above || !actorCovers(a, sx, sy))
			continue;
		if (a->_drawTrace.shadowMode) {
			// Translucent: it recolours whatever was drawn before it.
			if (tints)
				tints->push_back(a->_number);
		} else if (!top || a->_drawTrace.sequence > top->_drawTrace.sequence) {
			top = a;
		}
	}
	if (tints && top) {
		// Only tints drawn after the opaque owner recolour it.
		Common::Array<int> after;
		for (uint k = 0; k < tints->size(); k++)
			if (_vm->_actors[(*tints)[k]]->_drawTrace.sequence > top->_drawTrace.sequence)
				after.push_back((*tints)[k]);
		*tints = after;
	}
	return top;
}

int AgentBridge::objectAt(int sx, int sy) const {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	const int rx = sx + vs.xstart, ry = sy - vs.topline;
	int found = 0;
	for (int i = 1; i < _vm->_numLocalObjects; i++) {
		const ObjectData &od = _vm->_objs[i];
		if (objectDrawn(i) && rx >= od.x_pos && rx < od.x_pos + od.width && ry >= od.y_pos && ry < od.y_pos + od.height)
			found = od.obj_nr; // later objects are drawn over earlier ones
	}
	return found;
}

bool AgentBridge::objectDrawn(int i) const {
	// As ScummEngine::drawRoomObject decides: an object with a nonzero state is
	// drawn unless it has a parent whose state doesn't match parentstate.
	const int mask = (_vm->_game.version <= 2) ? kObjectStateIntrinsic : 0xF;
	const ObjectData *od = &_vm->_objs[i];
	if (od->obj_nr < 1 || !od->state)
		return false;
	while (od->parent) {
		const byte want = od->parentstate;
		od = &_vm->_objs[od->parent];
		if ((od->state & mask) != want)
			return false;
	}
	return _vm->getObjectImage(_vm->getOBIMFromObjectData(_vm->_objs[i]), _vm->getState(_vm->_objs[i].obj_nr)) != nullptr;
}

Common::String AgentBridge::actorDrawJson(const Actor *a) const {
	if (!actorDrawn(a))
		return "null";
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	const CostumeDrawTrace &t = a->_drawTrace;
	// Written pixels that nothing drawn later covers: later opaque actors, text.
	uint32 visible = 0;
	for (int y = t.bounds.top; y < t.bounds.bottom; y++)
		for (int x = t.bounds.left; x < t.bounds.right; x++) {
			if (!t.covers(x, y))
				continue;
			const int sx = x + t.originX - vs.xstart, sy = y + vs.topline;
			if (sx < 0 || sx >= _vm->_screenWidth || textAt(sx, sy))
				continue;
			if (!a->_drawTrace.shadowMode && actorAt(sx, sy, nullptr, t.sequence))
				continue;
			visible++;
		}
	Common::String limbs = "[";
	for (int l = 0; l < 16; l++)
		if (t.limbImage[l] >= 0)
			limbs += Common::String::format("%s[%d,%d]", limbs.size() > 1 ? "," : "", l, t.limbImage[l]);
	limbs += "]";
	return Common::String::format(
		"{\"order\":%u,\"rect\":[%d,%d,%d,%d],\"written\":%u,\"visible\":%u,\"hidden\":%u,\"outside\":%u,"
		"\"limbs\":%s,\"translucent\":%s}",
		t.sequence, t.bounds.left + t.originX - vs.xstart, t.bounds.top + vs.topline, t.bounds.width(), t.bounds.height(),
		t.written, visible, t.hidden, t.outside, limbs.c_str(), t.shadowMode ? "true" : "false");
}

Common::String AgentBridge::textJson() const {
	// Text in the room view: talk, and printed text. Verb text has its own
	// state in `verbs`.
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	const Common::Array<int16> &mask = textMask();
	Common::Rect r;
	uint32 n = 0;
	bool colors[256] = {};
	for (int sy = vs.topline; sy < vs.topline + vs.h && sy < _vm->_screenHeight; sy++)
		for (int sx = 0; sx < _vm->_screenWidth; sx++) {
			const int16 c = mask[sy * _vm->_screenWidth + sx];
			if (c < 0)
				continue;
			n++;
			colors[c] = true;
			if (r.isEmpty())
				r = Common::Rect(sx, sy, sx + 1, sy + 1);
			else
				r.extend(Common::Rect(sx, sy, sx + 1, sy + 1));
		}
	Common::String cols = "[";
	for (int c = 0; c < 256; c++)
		if (colors[c])
			cols += Common::String::format("%s%d", cols.size() > 1 ? "," : "", c);
	cols += "]";
	return Common::String::format("{\"pixels\":%u,\"rect\":[%d,%d,%d,%d],\"colors\":%s}",
		n, r.left, r.top, r.width(), r.height(), cols.c_str());
}

Common::String AgentBridge::pixelJson(int sx, int sy, Common::String &err) const {
	if (sx < 0 || sy < 0 || sx >= _vm->_screenWidth || sy >= _vm->_screenHeight) {
		err = Common::String::format("(%d,%d) is off screen (%dx%d)", sx, sy, _vm->_screenWidth, _vm->_screenHeight);
		return "";
	}
	Graphics::Surface *s = g_system->lockScreen();
	if (!s) {
		err = "lockScreen failed";
		return "";
	}
	int index = -1;
	byte rgb[3] = {0, 0, 0};
	if (s->format.bytesPerPixel == 1) {
		index = *(const byte *)s->getBasePtr(sx, sy);
		g_system->getPaletteManager()->grabPalette(rgb, index, 1);
	} else {
		uint32 c = s->format.bytesPerPixel == 2 ? *(const uint16 *)s->getBasePtr(sx, sy) : *(const uint32 *)s->getBasePtr(sx, sy);
		s->format.colorToRGB(c, rgb[0], rgb[1], rgb[2]);
	}
	g_system->unlockScreen();

	// Who drew it: the topmost layer at this point.
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	Common::String layer, extra;
	Common::Array<int> tints;
	const bool inRoom = sy >= vs.topline && sy < vs.topline + vs.h;
	if (textAt(sx, sy)) {
		layer = "\"text\"";
	} else if (!inRoom) {
		layer = "\"verbs\"";
		for (int slot = 1; slot < _vm->_numVerbs; slot++) {
			const VerbSlot &v = _vm->_verbs[slot];
			if (v.verbid && v.curmode && !v.saveid && v.curRect.contains(sx, sy))
				extra = Common::String::format(",\"verb\":%d", v.verbid);
		}
	} else if (const Actor *a = actorAt(sx, sy, &tints, 0)) {
		layer = "\"actor\"";
		extra = Common::String::format(",\"actor\":%d", a->_number);
	} else if (int obj = objectAt(sx, sy)) {
		layer = "\"object\"";
		extra = Common::String::format(",\"object\":%d", obj);
	} else {
		layer = "\"background\"";
	}
	if (inRoom && !tints.empty()) {
		extra += ",\"tinted_by\":[";
		for (uint k = 0; k < tints.size(); k++)
			extra += Common::String::format("%s%d", k ? "," : "", tints[k]);
		extra += "]";
	}
	return Common::String::format("\"x\":%d,\"y\":%d,\"index\":%d,\"rgb\":[%d,%d,%d],\"layer\":%s%s",
		sx, sy, index, rgb[0], rgb[1], rgb[2], layer.c_str(), extra.c_str());
}

Common::String AgentBridge::paletteJson() const {
	// The palette the game is using now, and the shadow table that translucent
	// actors (shadow mode) map the colours under them through.
	Common::String out = "\"palette\":[";
	for (int i = 0; i < 256; i++) {
		const byte *c = _vm->_currentPalette + 3 * i;
		out += Common::String::format("%s[%d,%d,%d]", i ? "," : "", c[0], c[1], c[2]);
	}
	out += "],\"shadow\":[";
	for (int i = 0; i < 256; i++)
		out += Common::String::format("%s%d", i ? "," : "", _vm->_shadowPalette ? _vm->_shadowPalette[i] : i);
	return out + "]";
}

Common::String AgentBridge::actorsJson() const {
	Common::String out = "[";
	bool first = true;
	VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	for (int i = 1; i < _vm->_numActors; i++) {
		Actor *a = _vm->_actors[i];
		if (!a || (!a->_costume && !a->isInCurrentRoom()))
			continue;
		Common::Point p = a->getRealPos();
		bool here = a->isInCurrentRoom();
		if (!first)
			out += ",";
		first = false;
		out += Common::String::format(
			"{\"id\":%d,\"name\":%s,\"room\":%d,\"in_room\":%s,\"x\":%d,\"y\":%d,\"screen_x\":%d,\"screen_y\":%d,"
			"\"facing\":%d,\"costume\":%d,\"moving\":%d,\"top\":%d,\"bottom\":%d,\"walkbox\":%d,\"zplane\":%d,"
			"\"visible\":%s,\"scale\":[%d,%d],\"elevation\":%d,\"shadow\":%d,\"anim_speed\":%d,\"drawn\":%s}",
			i, jstr(scummTextToPlain(a->getActorName())).c_str(), a->getRoom(), here ? "true" : "false",
			p.x, p.y, p.x - vs.xstart, p.y + vs.topline, a->getFacing(), a->_costume, a->_moving,
			a->_top + vs.topline, a->_bottom + vs.topline, a->_walkbox, here ? a->getClipZPlane() : 0,
			a->_visible ? "true" : "false", a->_scalex, a->_scaley, a->getElevation(), a->_shadowMode, a->getAnimSpeed(),
			actorDrawJson(a).c_str());
	}
	return out + "]";
}

Common::String AgentBridge::objectsJson() const {
	Common::String out = "[";
	bool first = true;
	VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	for (int i = 1; i < _vm->_numLocalObjects; i++) {
		const ObjectData &od = _vm->_objs[i];
		if (!od.obj_nr)
			continue;
		if (!first)
			out += ",";
		first = false;
		int sx = od.x_pos - vs.xstart;
		int sy = od.y_pos + vs.topline;
		// Where actors walk to for this object. In v6 this comes from the
		// current state's image hotspot, so ask the engine rather than
		// reading walk_x/walk_y.
		int wx, wy;
		_vm->getObjectXYPos(od.obj_nr, wx, wy);
		out += Common::String::format(
			"{\"id\":%d,\"name\":%s,\"state\":%d,\"x\":%d,\"y\":%d,\"w\":%d,\"h\":%d,"
			"\"screen\":[%d,%d,%d,%d],\"walk\":[%d,%d],\"untouchable\":%s,\"parent\":%d,\"drawn\":%s}",
			od.obj_nr, jstr(objectName(od.obj_nr)).c_str(), _vm->getState(od.obj_nr),
			od.x_pos, od.y_pos, od.width, od.height, sx, sy, od.width, od.height,
			wx, wy,
			_vm->getClass(od.obj_nr, kObjectClassUntouchable) ? "true" : "false", od.parent,
			objectDrawn(i) ? "true" : "false");
	}
	return out + "]";
}

Common::String AgentBridge::verbsJson() const {
	Common::String out = "[";
	bool first = true;
	for (int slot = 1; slot < _vm->_numVerbs; slot++) {
		const VerbSlot &v = _vm->_verbs[slot];
		if (!v.verbid)
			continue;
		// The text as drawn: the engine expands %v{} %n{} %s{} %i{} codes
		// (sentence lines, dialogue choices) when it draws the verb.
		Common::String name;
		if (v.type == kTextVerbType) {
			const byte *p = _vm->getResourceAddress(rtVerb, slot);
			if (p) {
				byte buf[512];
				_vm->convertMessageToString(p, buf, sizeof(buf));
				name = scummTextToPlain(buf);
			}
		}
		if (!first)
			out += ",";
		first = false;
		// Verbs put away with saveVerbs keep their mode but are not drawn.
		const char *mode = v.saveid ? "hidden" : v.curmode == 1 ? "visible" : (v.curmode == 2 ? "dimmed" : "hidden");
		out += Common::String::format(
			"{\"id\":%d,\"slot\":%d,\"name\":%s,\"mode\":\"%s\",\"key\":%d,\"rect\":[%d,%d,%d,%d],\"image\":%s,"
			"\"highlighted\":%s,\"color\":%d,\"hicolor\":%d,\"dimcolor\":%d,\"bkcolor\":%d,\"charset\":%d,\"center\":%s}",
			v.verbid, slot, jstr(name).c_str(), mode, v.key,
			v.curRect.left, v.curRect.top, v.curRect.width(), v.curRect.height(), v.type == kImageVerbType ? "true" : "false",
			_vm->_verbMouseOver == slot ? "true" : "false", v.color, v.hicolor, v.dimcolor, v.bkcolor, v.charset_nr,
			v.center ? "true" : "false");
	}
	return out + "]";
}

Common::String AgentBridge::inventoryJson() const {
	Common::String out = "[";
	bool first = true;
	int egoId = _vm->VAR_EGO != 0xFF ? _vm->_scummVars[_vm->VAR_EGO] : -1;
	for (int i = 0; i < _vm->_numInventory; i++) {
		int obj = _vm->_inventory[i];
		if (!obj)
			continue;
		int owner = _vm->getOwner(obj);
		if (!first)
			out += ",";
		first = false;
		out += Common::String::format("{\"id\":%d,\"name\":%s,\"owner\":%d,\"ego\":%s}",
			obj, jstr(objectName(obj)).c_str(), owner, owner == egoId ? "true" : "false");
	}
	return out + "]";
}

Common::String AgentBridge::scriptsJson() const {
	Common::String out = "[";
	bool first = true;
	for (int i = 0; i < NUM_SCRIPT_SLOT; i++) {
		const ScriptSlot &s = _vm->vm.slot[i];
		if (s.status == ssDead)
			continue;
		if (!first)
			out += ",";
		first = false;
		out += Common::String::format("{\"slot\":%d,\"number\":%d,\"status\":%d,\"where\":%d,\"freeze\":%d,\"cutscene_override\":%d}",
			i, s.number, s.status, s.where, s.freezeCount, s.cutsceneOverride);
	}
	return out + "]";
}

Common::String AgentBridge::stateJson() const {
	VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	Actor *a = ego();
	Common::String egoJson = "null";
	if (a)
		egoJson = Common::String::format("{\"id\":%d,\"x\":%d,\"y\":%d,\"moving\":%d}",
			a->_number, a->getRealPos().x, a->getRealPos().y, a->_moving);
	return Common::String::format(
		"\"mode\":\"%s\",\"room\":%d,\"ego\":%s,"
		"\"screen\":{\"w\":%d,\"h\":%d,\"main_top\":%d,\"main_h\":%d,\"scroll_x\":%d},"
		"\"camera\":{\"x\":%d,\"y\":%d},\"mouse\":{\"x\":%d,\"y\":%d},"
		"\"flags\":{\"idle\":%s,\"userput\":%d,\"cursor\":%d,\"cutscene\":%d,\"talking\":%s,\"talk_actor\":%d,\"sentence\":%d},"
		"\"actors\":%s,\"objects\":%s,\"verbs\":%s,\"inventory\":%s,\"text\":%s",
		_stepped ? "stepped" : "realtime", _vm->_currentRoom, egoJson.c_str(),
		_vm->_screenWidth, _vm->_screenHeight, vs.topline, vs.h, vs.xstart,
		_vm->camera._cur.x, _vm->camera._cur.y, _vm->_mouse.x, _vm->_mouse.y,
		isIdle() ? "true" : "false", _vm->_userPut, _vm->_cursor.state, _vm->vm.cutSceneStackPointer,
		_vm->_haveMsg ? "true" : "false", _vm->getTalkingActor(), _vm->_sentenceNum,
		actorsJson().c_str(), objectsJson().c_str(), verbsJson().c_str(), inventoryJson().c_str(),
		textJson().c_str());
}

// ---------------------------------------------------------------------------
// Actions

bool AgentBridge::screenshot(const Common::String &path, Common::String &err) {
	Graphics::Surface *s = g_system->lockScreen();
	if (!s) {
		err = "lockScreen failed";
		return false;
	}
	int w = s->w, h = s->h;
	Common::Array<byte> rgb;
	rgb.resize(w * h * 3);
	byte pal[256 * 3];
	if (s->format.bytesPerPixel == 1)
		g_system->getPaletteManager()->grabPalette(pal, 0, 256);
	for (int y = 0; y < h; y++) {
		for (int x = 0; x < w; x++) {
			byte r, g, b;
			if (s->format.bytesPerPixel == 1) {
				byte c = *(const byte *)s->getBasePtr(x, y);
				r = pal[c * 3];
				g = pal[c * 3 + 1];
				b = pal[c * 3 + 2];
			} else {
				uint32 px = s->getPixel(x, y);
				s->format.colorToRGB(px, r, g, b);
			}
			byte *d = &rgb[(y * w + x) * 3];
			d[0] = r;
			d[1] = g;
			d[2] = b;
		}
	}
	g_system->unlockScreen();
	if (!writeRgbPng(path.c_str(), w, h, rgb)) {
		err = Common::String::format("cannot write %s: %s", path.c_str(), strerror(errno));
		return false;
	}
	return true;
}

void AgentBridge::injectMouse(int x, int y) {
	Common::Event ev;
	ev.type = Common::EVENT_MOUSEMOVE;
	ev.mouse = Common::Point(x, y);
	Common::Array<Common::Event> action;
	action.push_back(ev);
	queueAction(action);
}

void AgentBridge::injectClick(int x, int y, bool right) {
	// Like a real player: the pointer arrives first and the press happens on a
	// later frame. Game scripts commonly track the hovered object from the
	// mouse position (e.g. a "mouse watch" thread) and read it on click.
	injectMouse(x, y);
	Common::Array<Common::Event> action;
	Common::Event ev;
	ev.mouse = Common::Point(x, y);
	ev.type = right ? Common::EVENT_RBUTTONDOWN : Common::EVENT_LBUTTONDOWN;
	action.push_back(ev);
	ev.type = right ? Common::EVENT_RBUTTONUP : Common::EVENT_LBUTTONUP;
	action.push_back(ev);
	queueAction(action);
}

bool AgentBridge::injectKey(const Common::String &nameIn, Common::String &err) {
	Common::String name = nameIn;
	Common::KeyState ks;
	if (name.size() == 1) {
		char c = name[0];
		char lower = (c >= 'A' && c <= 'Z') ? c - 'A' + 'a' : c;
		ks = Common::KeyState((Common::KeyCode)lower, c, (c >= 'A' && c <= 'Z') ? Common::KBD_SHIFT : 0);
	} else {
		name.toLowercase();
		if (name == "esc" || name == "escape")
			ks = Common::KeyState(Common::KEYCODE_ESCAPE, Common::ASCII_ESCAPE);
		else if (name == "enter" || name == "return")
			ks = Common::KeyState(Common::KEYCODE_RETURN, Common::ASCII_RETURN);
		else if (name == "space")
			ks = Common::KeyState(Common::KEYCODE_SPACE, ' ');
		else if (name == "tab")
			ks = Common::KeyState(Common::KEYCODE_TAB, Common::ASCII_TAB);
		else if (name == "backspace")
			ks = Common::KeyState(Common::KEYCODE_BACKSPACE, Common::ASCII_BACKSPACE);
		else if (name.size() >= 2 && name[0] == 'f') {
			int n;
			if (!parseInt(Common::String(name.c_str() + 1), n) || n < 1 || n > 12) {
				err = "unknown key " + nameIn;
				return false;
			}
			ks = Common::KeyState((Common::KeyCode)(Common::KEYCODE_F1 + n - 1), Common::ASCII_F1 + n - 1);
		} else {
			err = "unknown key " + nameIn + " (use a single character, esc, enter, space, tab, backspace or f1-f12)";
			return false;
		}
	}
	Common::Array<Common::Event> action;
	Common::Event ev;
	ev.type = Common::EVENT_KEYDOWN;
	ev.kbd = ks;
	action.push_back(ev);
	ev.type = Common::EVENT_KEYUP;
	action.push_back(ev);
	queueAction(action);
	return true;
}

bool AgentBridge::objectScreenCenter(int obj, int &x, int &y, Common::String &err) const {
	VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	if (obj > 0 && obj < _vm->_numActors) {
		Actor *a = _vm->_actors[obj];
		if (!a->isInCurrentRoom()) {
			err = Common::String::format("actor %d is not in the current room", obj);
			return false;
		}
		x = a->getRealPos().x - vs.xstart;
		y = (a->_top + a->_bottom) / 2 + vs.topline;
		if (a->_bottom <= a->_top)
			y = a->getRealPos().y - 20 + vs.topline;
	} else {
		int i;
		for (i = 1; i < _vm->_numLocalObjects; i++)
			if (_vm->_objs[i].obj_nr == obj)
				break;
		if (i >= _vm->_numLocalObjects) {
			err = Common::String::format("object %d is not in the current room", obj);
			return false;
		}
		const ObjectData &od = _vm->_objs[i];
		x = od.x_pos + od.width / 2 - vs.xstart;
		y = od.y_pos + od.height / 2 + vs.topline;
	}
	if (x < 0 || x >= _vm->_screenWidth || y < vs.topline || y >= vs.topline + vs.h) {
		err = Common::String::format("object %d is off screen at (%d,%d); scroll the camera first", obj, x, y);
		return false;
	}
	return true;
}

// ---------------------------------------------------------------------------
// Command dispatch

// ---------------------------------------------------------------------------
// Commands (declared in agent_bridge_commands.h)

int BridgeArgs::num(uint i, int dflt) const {
	int v;
	return has(i) && parseInt(values[i], v) ? v : dflt;
}

const AgentBridge::CommandSpec *AgentBridge::commands(uint &count) {
	static const CommandSpec table[] = {
#define BRIDGE_COMMAND(name, handler, args, reply, about) { #name, &AgentBridge::handler, args, reply, about },
#include "scumm/agent_bridge_commands.h"
#undef BRIDGE_COMMAND
	};
	count = ARRAYSIZE(table);
	return table;
}

namespace {

/** One declared argument: NAME:kind, [NAME:kind] or [word]. */
struct ArgSpec {
	Common::String name, kind;
	bool optional = false, literal = false;
};

Common::Array<ArgSpec> parseArgSpecs(const char *decl) {
	Common::Array<ArgSpec> out;
	Common::Array<Common::String> words = tokenize(decl);
	for (uint i = 0; i < words.size(); i++) {
		ArgSpec a;
		Common::String w = words[i];
		if (w.hasPrefix("[") && w.hasSuffix("]")) {
			a.optional = true;
			w = Common::String(w.c_str() + 1, w.size() - 2);
		}
		const char *colon = strchr(w.c_str(), ':');
		if (colon) {
			a.name = Common::String(w.c_str(), colon);
			a.kind = colon + 1;
		} else {
			a.name = w;
			a.kind = "flag";
			a.literal = true;
		}
		out.push_back(a);
	}
	return out;
}

bool isNumberKind(const Common::String &kind) {
	return kind == "int" || kind == "object" || kind == "verb" || kind == "var" || kind == "bitvar";
}

/** Check a token against its kind; on failure, why. */
bool checkArg(const ArgSpec &spec, const Common::String &tok, Common::String &why) {
	int v;
	if (isNumberKind(spec.kind)) {
		if (parseInt(tok, v))
			return true;
		why = Common::String::format("%s must be a number, not '%s'", spec.name.c_str(), tok.c_str());
		if (spec.kind != "int")
			why += " (tools/maniac takes names and translates them)";
		return false;
	}
	if (strchr(spec.kind.c_str(), '|')) {
		Common::Array<Common::String> choices;
		Common::String cur;
		for (const char *p = spec.kind.c_str();; p++) {
			if (*p == '|' || !*p) {
				if (cur == tok)
					return true;
				cur.clear();
				if (!*p)
					break;
			} else {
				cur += *p;
			}
		}
		why = Common::String::format("%s must be one of %s, not '%s'", spec.name.c_str(), spec.kind.c_str(), tok.c_str());
		return false;
	}
	return true;
}

} // End of anonymous namespace

Common::String AgentBridge::helpJson() const {
	uint n;
	const CommandSpec *table = commands(n);
	Common::String out = Common::String::format("\"protocol\":%d,\"commands\":[", (int)kBridgeProtocol);
	for (uint i = 0; i < n; i++) {
		if (i)
			out += ",";
		out += "{\"name\":" + jstr(table[i].name) + ",\"args\":[";
		Common::Array<ArgSpec> specs = parseArgSpecs(table[i].args);
		for (uint k = 0; k < specs.size(); k++) {
			const ArgSpec &a = specs[k];
			Common::String kind = strchr(a.kind.c_str(), '|') ? Common::String("choice") : a.kind;
			out += Common::String::format("%s{\"name\":%s,\"kind\":%s,\"optional\":%s", k ? "," : "",
				jstr(a.name).c_str(), jstr(kind).c_str(), a.optional ? "true" : "false");
			if (kind == "choice") {
				out += ",\"values\":[";
				Common::String cur;
				bool first = true;
				for (const char *p = a.kind.c_str();; p++) {
					if (*p == '|' || !*p) {
						out += (first ? "" : ",") + jstr(cur);
						first = false;
						cur.clear();
						if (!*p)
							break;
					} else {
						cur += *p;
					}
				}
				out += "]";
			}
			out += "}";
		}
		out += "],\"reply\":[";
		Common::Array<Common::String> fields = tokenize(table[i].reply);
		for (uint k = 0; k < fields.size(); k++)
			out += (k ? "," : "") + jstr(fields[k]);
		out += "],\"about\":" + jstr(table[i].about) + "}";
	}
	return out + "]";
}

void AgentBridge::execute(const Common::String &line) {
	Common::Array<Common::String> t = tokenize(line);
	if (t.empty())
		return;
	Common::String cmd = t[0];
	cmd.toLowercase();

	uint n;
	const CommandSpec *table = commands(n);
	const CommandSpec *spec = nullptr;
	for (uint i = 0; i < n && !spec; i++)
		if (cmd == table[i].name)
			spec = &table[i];
	if (!spec) {
		Common::String names;
		for (uint i = 0; i < n; i++)
			names += Common::String(i ? " " : "") + table[i].name;
		replyError("unknown command '" + t[0] + "'; commands: " + names + " (help describes them)");
		return;
	}

	// Match the tokens to the declared arguments, in order.
	Common::Array<ArgSpec> specs = parseArgSpecs(spec->args);
	BridgeArgs args;
	args.values.resize(specs.size());
	args.present.resize(specs.size());
	uint next = 1;
	for (uint i = 0; i < specs.size(); i++) {
		args.present[i] = false;
		const ArgSpec &a = specs[i];
		if (a.literal) {
			if (next < t.size() && t[next].equalsIgnoreCase(a.name)) {
				args.present[i] = true;
				args.values[i] = a.name;
				next++;
			}
			continue;
		}
		if (next >= t.size()) {
			if (!a.optional) {
				replyError(Common::String::format("%s: missing %s (usage: %s %s)", spec->name, a.name.c_str(), spec->name, spec->args));
				return;
			}
			continue;
		}
		Common::String why;
		if (!checkArg(a, t[next], why)) {
			replyError(Common::String::format("%s: %s", spec->name, why.c_str()));
			return;
		}
		args.present[i] = true;
		args.values[i] = t[next++];
	}
	if (next < t.size()) {
		replyError(Common::String::format("%s: unexpected argument '%s' (usage: %s %s)", spec->name, t[next].c_str(), spec->name, spec->args));
		return;
	}
	(this->*(spec->handler))(args);
}

static Common::String xyJson(int x, int y) {
	return Common::String::format("\"x\":%d,\"y\":%d", x, y);
}

void AgentBridge::cmdPing(const BridgeArgs &) {
	reply("\"pong\":true");
}

void AgentBridge::cmdHelp(const BridgeArgs &) {
	reply(helpJson());
}

void AgentBridge::cmdQuit(const BridgeArgs &) {
	reply("");
	Engine::quitGame();
	_stepped = false;
}

void AgentBridge::cmdMode(const BridgeArgs &a) {
	_stepped = (a.str(0) == "stepped");
	reply("\"mode\":" + jstr(a.str(0)));
}

void AgentBridge::cmdStep(const BridgeArgs &a) {
	_budget = MAX(a.num(0, 1), 0);
	_pending = kPendingStep;
}

void AgentBridge::cmdWaitIdle(const BridgeArgs &a) {
	_budget = MAX(a.num(0, 600), 0);
	_idleStreak = 0;
	_pending = kPendingIdle;
}

void AgentBridge::cmdState(const BridgeArgs &) {
	reply(stateJson());
}

void AgentBridge::cmdActors(const BridgeArgs &) {
	reply("\"actors\":" + actorsJson());
}

void AgentBridge::cmdObjects(const BridgeArgs &) {
	reply("\"objects\":" + objectsJson());
}

void AgentBridge::cmdVerbs(const BridgeArgs &) {
	reply("\"verbs\":" + verbsJson());
}

void AgentBridge::cmdInventory(const BridgeArgs &) {
	reply("\"inventory\":" + inventoryJson());
}

void AgentBridge::cmdScripts(const BridgeArgs &) {
	reply("\"scripts\":" + scriptsJson());
}

void AgentBridge::cmdEvents(const BridgeArgs &) {
	Common::String out = "\"events\":[";
	for (uint i = 0; i < _events.size(); i++) {
		if (i)
			out += ",";
		out += _events[i];
	}
	_events.clear();
	reply(out + "]");
}

void AgentBridge::cmdText(const BridgeArgs &) {
	reply("\"text\":" + textJson());
}

void AgentBridge::cmdPixel(const BridgeArgs &a) {
	Common::String err;
	Common::String body = pixelJson(a.num(0), a.num(1), err);
	if (body.empty())
		replyError(err);
	else
		reply(body);
}

void AgentBridge::cmdPalette(const BridgeArgs &) {
	reply(paletteJson());
}

void AgentBridge::cmdScreenshot(const BridgeArgs &a) {
	Common::String err;
	if (screenshot(a.str(0), err))
		reply("\"path\":" + jstr(a.str(0)));
	else
		replyError(err);
}

void AgentBridge::cmdMouse(const BridgeArgs &a) {
	injectMouse(a.num(0), a.num(1));
	reply(xyJson(a.num(0), a.num(1)));
}

void AgentBridge::cmdClick(const BridgeArgs &a) {
	injectClick(a.num(0), a.num(1), a.has(2));
	reply(xyJson(a.num(0), a.num(1)));
}

void AgentBridge::cmdClickRoom(const BridgeArgs &a) {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	int sx = a.num(0) - vs.xstart, sy = a.num(1) + vs.topline;
	if (sx < 0 || sx >= _vm->_screenWidth) {
		replyError(Common::String::format("room point (%d,%d) is off screen (scroll_x=%d)", a.num(0), a.num(1), vs.xstart));
		return;
	}
	injectClick(sx, sy, a.has(2));
	reply(xyJson(sx, sy));
}

void AgentBridge::cmdClickObject(const BridgeArgs &a) {
	Common::String err;
	int x, y;
	if (!objectScreenCenter(a.num(0), x, y, err)) {
		replyError(err);
		return;
	}
	injectClick(x, y, a.has(1));
	reply(xyJson(x, y));
}

void AgentBridge::cmdClickVerb(const BridgeArgs &a) {
	int slot = _vm->getVerbSlot(a.num(0), 0);
	if (!slot) {
		replyError(Common::String::format("verb %d not found", a.num(0)));
		return;
	}
	const VerbSlot &v = _vm->_verbs[slot];
	if (v.curmode != 1) {
		replyError(Common::String::format("verb %d is not visible (mode %d)", a.num(0), v.curmode));
		return;
	}
	int x = (v.curRect.left + v.curRect.right) / 2, y = (v.curRect.top + v.curRect.bottom) / 2;
	injectClick(x, y, false);
	reply(xyJson(x, y));
}

void AgentBridge::cmdKey(const BridgeArgs &a) {
	Common::String err;
	if (injectKey(a.str(0), err))
		reply("");
	else
		replyError(err);
}

bool AgentBridge::checkVar(int n) {
	if (n >= 0 && n < _vm->_numVariables)
		return true;
	replyError(Common::String::format("variable %d out of range (0..%d)", n, _vm->_numVariables - 1));
	return false;
}

bool AgentBridge::checkBitVar(int n) {
	if (n >= 0 && n < _vm->_numBitVariables)
		return true;
	replyError(Common::String::format("bit variable %d out of range (0..%d)", n, _vm->_numBitVariables - 1));
	return false;
}

void AgentBridge::replyVar(int n) {
	reply(Common::String::format("\"var\":%d,\"value\":%d", n, _vm->_scummVars[n]));
}

void AgentBridge::replyBitVar(int n) {
	reply(Common::String::format("\"bitvar\":%d,\"value\":%d", n, (_vm->_bitVars[n >> 3] >> (n & 7)) & 1));
}

void AgentBridge::cmdVar(const BridgeArgs &a) {
	if (checkVar(a.num(0)))
		replyVar(a.num(0));
}

void AgentBridge::cmdSetVar(const BridgeArgs &a) {
	if (!checkVar(a.num(0)))
		return;
	_vm->_scummVars[a.num(0)] = a.num(1);
	replyVar(a.num(0));
}

void AgentBridge::cmdBitVar(const BridgeArgs &a) {
	if (checkBitVar(a.num(0)))
		replyBitVar(a.num(0));
}

void AgentBridge::cmdSetBitVar(const BridgeArgs &a) {
	const int n = a.num(0);
	if (!checkBitVar(n))
		return;
	if (a.num(1))
		_vm->_bitVars[n >> 3] |= (1 << (n & 7));
	else
		_vm->_bitVars[n >> 3] &= ~(1 << (n & 7));
	replyBitVar(n);
}

void AgentBridge::cmdSeed(const BridgeArgs &a) {
	_vm->_rnd.setSeed(a.num(0));
	reply(Common::String::format("\"seed\":%d", a.num(0)));
}

} // End of namespace Scumm
