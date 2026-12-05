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

/* Agent bridge
 *
 * Lets an external agent drive a running SCUMM game over a Unix domain
 * socket: step the engine frame by frame, inject input, read game state,
 * take screenshots and collect dialogue/room events.
 *
 * Enabled only when the SCUMM_AGENT_SOCKET environment variable is set.
 * Protocol: one text command per line in, one JSON object per line out.
 * See docs/bridge-protocol.md in the Maniac Machines repository.
 */

#ifndef SCUMM_AGENT_BRIDGE_H
#define SCUMM_AGENT_BRIDGE_H

#include "common/array.h"
#include "common/events.h"
#include "common/str.h"
#include "common/scummsys.h"

namespace Scumm {

class ScummEngine;
class Actor;

class AgentBridge {
public:
	/** Returns nullptr unless SCUMM_AGENT_SOCKET is set. */
	static AgentBridge *createFromEnvironment(ScummEngine *vm);
	~AgentBridge();

	/** Called by the main loop once per engine frame, before the frame wait. */
	void frameBoundary();
	/** In stepped mode the engine must not sleep between frames. */
	bool skipFrameDelay() const { return _stepped; }

	/** Hooks called by the engine. */
	void onTalk(int actor, const byte *text);
	void onPrint(int slot, const byte *text);
	void onRoomEntered(int room);
	void onFatalError(const char *msg);

private:
	enum Pending { kPendingNone, kPendingStep, kPendingIdle };

	AgentBridge(ScummEngine *vm, int listenFd, const Common::String &path, bool stepped);

	void acceptClient(int timeoutMs);
	bool readCommands(int timeoutMs);
	void dropClient();
	void send(const Common::String &json);
	void reply(const Common::String &body);
	void replyError(const Common::String &msg);
	void pushEvent(const Common::String &json);

	void execute(const Common::String &line);
	/** Release the next queued input action and account for one engine frame. */
	void letFrameRun();
	void queueAction(const Common::Array<Common::Event> &events);
	bool isIdle() const;
	Actor *ego() const;

	// Command implementations; return a JSON fragment (without braces).
	Common::String stateJson() const;
	Common::String actorsJson() const;
	Common::String objectsJson() const;
	Common::String verbsJson() const;
	Common::String inventoryJson() const;
	Common::String scriptsJson() const;
	Common::String objectName(int obj) const;

	bool screenshot(const Common::String &path, Common::String &err);
	void injectMouse(int x, int y);
	void injectClick(int x, int y, bool right);
	bool injectKey(const Common::String &name, Common::String &err);
	bool objectScreenCenter(int obj, int &x, int &y, Common::String &err) const;

	ScummEngine *_vm;
	int _listenFd;
	int _clientFd;
	Common::String _path;
	Common::String _inBuf;
	bool _stepped;
	uint32 _frame;

	Pending _pending;
	int _budget;
	int _idleStreak;
	int _idleNeeded;

	Common::Array<Common::String> _events;
	/** Injected input, one action (e.g. move+press+release) released per frame. */
	Common::Array<Common::Array<Common::Event> > _inputQueue;
};

} // End of namespace Scumm

#endif
