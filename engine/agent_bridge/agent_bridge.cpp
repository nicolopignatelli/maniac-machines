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

// The bridge uses POSIX sockets and stdio, which ScummVM normally forbids in
// engine code.
#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include <errno.h>
#include <fcntl.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <sys/socket.h>
#include <sys/un.h>
#include <unistd.h>

#include "common/log.h"
#include "common/system.h"
#include "common/textconsole.h"

#include "scumm/actor.h"
#include "scumm/agent_bridge/agent_bridge.h"
#include "scumm/agent_bridge/bridge_json.h"
#include "scumm/agent_bridge/bridge_util.h"
#include "scumm/scumm.h"
#include "scumm/script.h"

namespace Scumm {

// ---------------------------------------------------------------------------
// The engine's observer (engines/scumm/observer.h)

void prepareEngineObserver() {
	AgentBridge::installHandlersFromEnvironment();
}

EngineObserver *createEngineObserver(ScummEngine *vm) {
	return AgentBridge::createFromEnvironment(vm);
}

// ---------------------------------------------------------------------------
// Errors and warnings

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
// Lifetime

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
	// Record what each actor and text draw puts on screen, so the bridge can
	// tell what is visible where (bridge_screen.cpp).
	_vm->_traceDraws = true;
	initSound();
}

AgentBridge::~AgentBridge() {
	if (s_activeBridge == this) {
		s_activeBridge = nullptr;
		Common::setLogWatcher(nullptr);
	}
	if (_record) {
		JsonWriter w;
		Common::String err;
		if (!stopRecording(w, err))
			warning("agent bridge: %s", err.c_str());
	}
	if (_clientFd >= 0)
		close(_clientFd);
	if (_listenFd >= 0)
		close(_listenFd);
	unlink(_path.c_str());
}

// ---------------------------------------------------------------------------
// The frame loop: time control

void AgentBridge::frameBoundary() {
	// The frame that just ran: its sound, what it did to sounds, whether it
	// moved the camera.
	if (_frame != _soundFrame) {
		_soundFrame = _frame;
		mixFrame();
		updateSounds();
		updateVoice();
		updateCamera();
	}

	for (;;) {
		acceptClient(0);

		if (_pending == kPendingStep) {
			if (_budget > 0) {
				_budget--;
				letFrameRun();
				return;
			}
			_pending = kPendingNone;
			reply();
		} else if (_pending == kPendingIdle) {
			_idleStreak = isIdle() ? _idleStreak + 1 : 0;
			const bool idle = _idleStreak >= _idleNeeded;
			if (idle || _budget <= 0) {
				_pending = kPendingNone;
				JsonWriter w;
				reply(w.beginObject().field("idle", idle).endObject());
			} else {
				_budget--;
				letFrameRun();
				return;
			}
		} else if (_pending == kPendingSaveLoad) {
			// The engine saves or loads during the frame after the request
			// (scummLoop_handleSaveLoad) and tells us in onSaveLoad.
			if (_saveLoadDone || _budget <= 0) {
				_pending = kPendingNone;
				const char *what = _saveLoadAsked == 1 ? "save" : "load";
				_saveLoadAsked = 0;
				if (!_saveLoadDone) {
					replyError(Common::String::format("the engine did not %s slot %d", what, _saveLoadSlot));
				} else if (!_saveLoadOk) {
					replyError(Common::String::format("could not %s slot %d (%s)", what, _saveLoadSlot, _saveLoadFile.c_str()));
				} else {
					JsonWriter w;
					reply(w.beginObject().field("slot", _saveLoadSlot).field("file", _saveLoadFile).endObject());
				}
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
	// How long the frame lasts in game time: what the main loop reads right
	// after this returns (ScummEngine::go).
	const int next = _vm->VAR_TIMER_NEXT != 0xFF ? _vm->_scummVars[_vm->VAR_TIMER_NEXT] : 4;
	_frameTicks = MAX(next, 1);
	_frame++;
}

void AgentBridge::queueAction(const Common::Array<Common::Event> &events) {
	_inputQueue.push_back(events);
}

void AgentBridge::updateCamera() {
	const int x = _vm->camera._cur.x;
	_cameraMoved = _cameraLastX >= 0 && x != _cameraLastX;
	_cameraLastX = x;
}

// The camera need not move every frame while it scrolls: following an actor,
// it keeps their pace (moveCamera). So whether it is at rest takes where it
// is going: the actor it catches up with, or its destination
// (where it pans to), as far as the room's edges let it. (Following an actor into a room's edge,
// the engine keeps _movingToActor set for good, held at the edge.)
bool AgentBridge::cameraMoving() const {
	if (_cameraMoved)
		return true;
	const CameraData &c = _vm->camera;
	int target = c._dest.x;
	if (c._mode == kFollowActorCameraMode && c._movingToActor && c._follows && c._follows < _vm->_numActors)
		target = _vm->_actors[c._follows]->getPos().x;
	if (_vm->VAR_CAMERA_MIN_X != 0xFF)
		target = MAX<int>(target, _vm->_scummVars[_vm->VAR_CAMERA_MIN_X]);
	if (_vm->VAR_CAMERA_MAX_X != 0xFF)
		target = MIN<int>(target, _vm->_scummVars[_vm->VAR_CAMERA_MAX_X]);
	target = CLIP<int>(target, _vm->_screenWidth / 2, _vm->_roomWidth - _vm->_screenWidth / 2);
	// Scrolling by columns, it stops in the target's column.
	return _vm->scrollsByPixel() ? target != c._cur.x : target / 8 != c._cur.x / 8;
}

Actor *AgentBridge::ego() const {
	if (_vm->VAR_EGO == 0xFF)
		return nullptr;
	int id = _vm->_scummVars[_vm->VAR_EGO];
	if (id <= 0 || id >= _vm->_numActors)
		return nullptr;
	return _vm->_actors[id];
}

// Whether the game waits for the player. The engine has no such notion, so
// this is either the game's own say (a variable it declares, see
// idle_source) or a convention of how games are scripted
// (docs/bridge-protocol.md, Idle): no cutscene, input enabled, nobody
// talking, no sentence pending and the player's actor standing still.
// Either way, not while injected input is still queued nor while the camera
// moves: clicks in room coordinates become screen points when they are
// queued, so the room must hold still under them.
bool AgentBridge::isIdle() const {
	if (!_inputQueue.empty() || cameraMoving())
		return false;
	if (_idleVar >= 0) {
		if (_idleVarIsBit)
			return (_vm->_bitVars[_idleVar >> 3] >> (_idleVar & 7)) & 1;
		return _vm->_scummVars[_idleVar] != 0;
	}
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

Common::String AgentBridge::idleSource() const {
	if (_idleVar < 0)
		return "convention";
	return Common::String::format("%s %d", _idleVarIsBit ? "bitvar" : "var", _idleVar);
}

// ---------------------------------------------------------------------------
// Events

void AgentBridge::onTalk(int actor, const byte *text) {
	Common::String name;
	if (actor > 0 && actor < _vm->_numActors)
		name = scummTextToPlain(_vm->_actors[actor]->getActorName());
	const int voice = scummTextVoice(text);
	JsonWriter w;
	w.beginObject().field("type", "talk").field("frame", _frame).field("actor", actor == 0xFF ? -1 : actor)
		.field("actor_name", name).field("text", scummTextToPlain(text));
	if (voice >= 0)
		w.field("voice", voice);
	pushEvent(w.endObject());
	// The engine plays the voice once it draws the text (handleNextCharsetCode).
	_voiceQueued = voice;
	_voiceQueuedActor = actor == 0xFF ? -1 : actor;
}

// Text drawn straight onto the screen (printText and friends): it stays until
// something redraws that part of the screen, unlike speech.
void AgentBridge::onPrint(int slot, const byte *text) {
	JsonWriter w;
	w.beginObject().field("type", "print").field("frame", _frame).field("slot", slot)
		.field("text", scummTextToPlain(text)).endObject();
	pushEvent(w);
}

void AgentBridge::onRoomEntered(int room) {
	memset(_cycleSteps, 0, sizeof(_cycleSteps));  // the room brings its own cycles
	JsonWriter w;
	w.beginObject().field("type", "room").field("frame", _frame).field("room", room).endObject();
	pushEvent(w);
}

void AgentBridge::onColorCycle(int cycle) {
	if (cycle >= 1 && cycle <= 16)
		_cycleSteps[cycle - 1]++;
}

// A screen effect runs within a frame, the engine waiting between its steps:
// the screen as shown at each step is kept, for pixel and region to look at
// afterwards (`during`). Only the last effect of each phase is kept.
void AgentBridge::onScreenEffect(bool enter, int effect) {
	_screenEffectPhase = enter ? 1 : 0;
	ScreenEffectRecord &r = _screenEffects[_screenEffectPhase];
	r.effect = effect;
	r.frame = _frame;
	r.steps.clear();
}

void AgentBridge::onScreenEffectStep() {
	if (_screenEffectPhase < 0)
		return;
	ScreenEffectRecord &r = _screenEffects[_screenEffectPhase];
	r.steps.push_back(ShownScreen());
	if (!grabShownScreen(r.steps.back()))
		r.steps.back().pixels.clear();
}

void AgentBridge::onScreenEffectEnd() {
	if (_screenEffectPhase < 0)
		return;
	JsonWriter w;
	w.beginObject().field("type", "transition");
	writeTransition(w, _screenEffectPhase);
	w.endObject();
	pushEvent(w);
	_screenEffectPhase = -1;
}

// Every save and load, whoever asked for it (a script, the menu, a player's
// key, the bridge): an event, and after a load, nothing drawn before it is on
// screen any more.
bool AgentBridge::onSaveLoad(bool save, int slot, bool success, const Common::String &file) {
	if (!save && success) {
		memset(_cycleSteps, 0, sizeof(_cycleSteps));  // the saved room's cycles, from the start
		forgetDraws();
		_inputQueue.clear();
		_idleStreak = 0;
	}
	JsonWriter w;
	w.beginObject().field("type", save ? "save" : "load").field("frame", _frame).field("slot", slot)
		.field("ok", success).field("file", file).endObject();
	pushEvent(w);
	const bool asked = _saveLoadAsked == (save ? 1 : 2) && slot == _saveLoadSlot && !_saveLoadDone;
	if (asked) {
		_saveLoadDone = true;
		_saveLoadOk = success;
		_saveLoadFile = file;
	}
	return asked;
}

void AgentBridge::forgetDraws() {
	for (int i = 1; i < _vm->_numActors; i++)
		_vm->_actors[i]->_drawTrace.clear();
	_vm->_objectDrawTrace.clear();
	_vm->_textGlyphTrace.clear();
	_textMaskFrame = 0xFFFFFFFF;
}

void AgentBridge::onWarning(const char *msg) {
	JsonWriter w;
	w.beginObject().field("type", "warning").field("frame", _frame).field("text", msg).endObject();
	pushEvent(w);
}

void AgentBridge::onFatalError(const char *msg) {
	fprintf(stderr, "agent bridge: fatal engine error: %s\n", msg);
	if (_pending != kPendingNone) {
		_pending = kPendingNone;
		JsonWriter r;
		send(r.beginObject().field("ok", false).field("frame", _frame).field("error", msg).field("fatal", true)
			.endObject().str());
	}
	JsonWriter e;
	send(e.beginObject().field("event", "fatal").field("frame", _frame).field("error", msg).endObject().str());
}

} // End of namespace Scumm
