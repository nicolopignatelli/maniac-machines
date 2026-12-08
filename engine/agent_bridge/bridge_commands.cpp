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

// The bridge's commands, as agent_bridge_commands.h declares them: argument
// checking, dispatch, `help`, and one handler per command.

#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include <string.h>

#include "audio/mixer.h"
#include "common/system.h"
#include "engines/engine.h"

#include "scumm/agent_bridge/agent_bridge.h"
#include "scumm/agent_bridge/bridge_json.h"
#include "scumm/agent_bridge/bridge_util.h"
#include "scumm/gfx.h"
#include "scumm/scumm.h"
#include "scumm/verbs.h"

namespace Scumm {

int BridgeArgs::num(uint i, int dflt) const {
	int v;
	return has(i) && parseInt(values[i], v) ? v : dflt;
}

const AgentBridge::CommandSpec *AgentBridge::commands(uint &count) {
	static const CommandSpec table[] = {
#define BRIDGE_COMMAND(name, handler, args, reply, about) { #name, &AgentBridge::handler, args, reply, about },
#include "scumm/agent_bridge/agent_bridge_commands.h"
#undef BRIDGE_COMMAND
	};
	count = ARRAYSIZE(table);
	return table;
}

namespace {

/** One declared argument: NAME:kind, [NAME:kind] or [word]. */
struct ArgSpec {
	Common::String name, kind;
	Common::Array<Common::String> choices; ///< for a kind written a|b|c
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
		if (!colon) {
			a.name = w;
			a.kind = "flag";
			a.literal = true;
		} else {
			a.name = Common::String(w.c_str(), colon);
			a.kind = colon + 1;
			if (strchr(a.kind.c_str(), '|')) {
				Common::String cur;
				for (const char *p = a.kind.c_str();; p++) {
					if (*p == '|' || !*p) {
						a.choices.push_back(cur);
						cur.clear();
						if (!*p)
							break;
					} else {
						cur += *p;
					}
				}
				a.kind = "choice";
			}
		}
		out.push_back(a);
	}
	return out;
}

bool isNumberKind(const Common::String &kind) {
	return kind == "int" || kind == "object" || kind == "verb" || kind == "var" || kind == "bitvar";
}

/** Check a token against its declaration; on failure, why. */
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
	if (spec.kind == "choice") {
		Common::String all;
		for (uint i = 0; i < spec.choices.size(); i++) {
			if (spec.choices[i] == tok)
				return true;
			all += (i ? "|" : "") + spec.choices[i];
		}
		why = Common::String::format("%s must be one of %s, not '%s'", spec.name.c_str(), all.c_str(), tok.c_str());
		return false;
	}
	return true;
}

} // End of anonymous namespace

void AgentBridge::writeHelp(JsonWriter &w) const {
	uint n;
	const CommandSpec *table = commands(n);
	w.field("protocol", (int)kBridgeProtocol).key("commands").beginArray();
	for (uint i = 0; i < n; i++) {
		w.beginObject().field("name", table[i].name).key("args").beginArray();
		Common::Array<ArgSpec> specs = parseArgSpecs(table[i].args);
		for (uint k = 0; k < specs.size(); k++) {
			const ArgSpec &a = specs[k];
			w.beginObject().field("name", a.name).field("kind", a.kind).field("optional", a.optional);
			if (a.kind == "choice") {
				w.key("values").beginArray();
				for (uint c = 0; c < a.choices.size(); c++)
					w.value(a.choices[c]);
				w.endArray();
			}
			w.endObject();
		}
		w.endArray().key("reply").beginArray();
		Common::Array<Common::String> fields = tokenize(table[i].reply);
		for (uint k = 0; k < fields.size(); k++)
			w.value(fields[k]);
		w.endArray().field("about", table[i].about).endObject();
	}
	w.endArray();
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

// ---------------------------------------------------------------------------
// Handlers

static JsonWriter &xy(JsonWriter &w, int x, int y) {
	return w.beginObject().field("x", x).field("y", y).endObject();
}

void AgentBridge::cmdPing(const BridgeArgs &) {
	JsonWriter w;
	reply(w.beginObject().field("pong", true).endObject());
}

void AgentBridge::cmdHelp(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject();
	writeHelp(w);
	reply(w.endObject());
}

void AgentBridge::cmdQuit(const BridgeArgs &) {
	reply();
	Engine::quitGame();
	_stepped = false;
}

void AgentBridge::cmdMode(const BridgeArgs &a) {
	_stepped = (a.str(0) == "stepped");
	JsonWriter w;
	reply(w.beginObject().field("mode", a.str(0)).endObject());
}

void AgentBridge::cmdStep(const BridgeArgs &a) {
	_budget = MAX(a.num(0, 1), 0);
	_pending = kPendingStep;
}

void AgentBridge::cmdIdleSource(const BridgeArgs &a) {
	if (a.str(0) == "convention") {
		_idleVar = -1;
	} else {
		if (!a.has(1)) {
			replyError("idle_source: " + a.str(0) + " needs the variable's number N");
			return;
		}
		const bool bit = a.str(0) == "bitvar";
		if (!(bit ? checkBitVar(a.num(1)) : checkVar(a.num(1))))
			return;
		_idleVar = a.num(1);
		_idleVarIsBit = bit;
	}
	JsonWriter w;
	reply(w.beginObject().field("idle_source", idleSource()).endObject());
}

void AgentBridge::cmdWaitIdle(const BridgeArgs &a) {
	_budget = MAX(a.num(0, 600), 0);
	_idleStreak = 0;
	_pending = kPendingIdle;
}

void AgentBridge::cmdState(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject();
	writeState(w);
	reply(w.endObject());
}

void AgentBridge::cmdActors(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject().key("actors");
	writeActors(w);
	reply(w.endObject());
}

void AgentBridge::cmdObjects(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject().key("objects");
	writeObjects(w);
	reply(w.endObject());
}

void AgentBridge::cmdVerbs(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject().key("verbs");
	writeVerbs(w);
	reply(w.endObject());
}

void AgentBridge::cmdInventory(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject().key("inventory");
	writeInventory(w);
	reply(w.endObject());
}

void AgentBridge::cmdScripts(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject().key("scripts");
	writeScripts(w);
	reply(w.endObject());
}

void AgentBridge::cmdEvents(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject().key("events").beginArray();
	for (uint i = 0; i < _events.size(); i++)
		w.raw(_events[i]);
	_events.clear();
	reply(w.endArray().endObject());
}

void AgentBridge::cmdText(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject().key("text");
	writeText(w);
	reply(w.endObject());
}

// A rectangle in room coordinates as a screen rectangle; false (and why)
// unless the room view shows all of it.
static bool roomToScreen(const ScummEngine *vm, int &x, int &y, int width, int height, Common::String &err) {
	const VirtScreen &vs = vm->_virtscr[kMainVirtScreen];
	const int sx = x - vs.xstart, sy = y + vs.topline;
	if (sx < 0 || sx + width > vm->_screenWidth || y < 0 || y + height > vs.h) {
		err = Common::String::format("room (%d,%d) %dx%d is not all on screen (scroll_x=%d, room view %dx%d)",
		                             x, y, width, height, (int)vs.xstart, vm->_screenWidth, (int)vs.h);
		return false;
	}
	x = sx;
	y = sy;
	return true;
}

// `during PHASE STEP`: the screen kept at a step of the last screen effect of
// that phase (arguments 3-5 of pixel, 5-7 of region), or null for the screen now.
static bool duringArgs(const BridgeArgs &a, uint at, bool room, Common::String &err) {
	if (!a.has(at))
		return true;
	if (!a.has(at + 1) || !a.has(at + 2))
		err = "during needs a phase (leave or enter) and a step";
	else if (room)
		err = "during takes screen coordinates: the screen kept is as it was shown, not where the camera is now";
	return err.empty();
}

void AgentBridge::cmdPixel(const BridgeArgs &a) {
	Common::String err;
	JsonWriter w;
	w.beginObject();
	int x = a.num(0), y = a.num(1);
	const ShownScreen *shown = nullptr;
	if (!duringArgs(a, 3, a.has(2), err) || (a.has(3) && !(shown = effectStep(a.str(4), a.num(5), err)))) {
		replyError("pixel: " + err);
		return;
	}
	if (a.has(2) && !roomToScreen(_vm, x, y, 1, 1, err)) {
		replyError(err);
		return;
	}
	if (writePixel(w, x, y, err, shown))
		reply(w.endObject());
	else
		replyError(err);
}

void AgentBridge::cmdPalette(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject();
	writePalette(w);
	w.key("cycles");
	writeCycles(w);
	reply(w.endObject());
}

void AgentBridge::cmdScreenshot(const BridgeArgs &a) {
	Common::String err;
	if (!screenshot(a.str(0), err)) {
		replyError(err);
		return;
	}
	JsonWriter w;
	reply(w.beginObject().field("path", a.str(0)).endObject());
}

void AgentBridge::cmdMouse(const BridgeArgs &a) {
	injectMouse(a.num(0), a.num(1));
	JsonWriter w;
	reply(xy(w, a.num(0), a.num(1)));
}

void AgentBridge::cmdClick(const BridgeArgs &a) {
	injectClick(a.num(0), a.num(1), a.has(2));
	JsonWriter w;
	reply(xy(w, a.num(0), a.num(1)));
}

void AgentBridge::cmdClickRoom(const BridgeArgs &a) {
	const VirtScreen &vs = _vm->_virtscr[kMainVirtScreen];
	int sx = a.num(0) - vs.xstart, sy = a.num(1) + vs.topline;
	if (sx < 0 || sx >= _vm->_screenWidth) {
		replyError(Common::String::format("room point (%d,%d) is off screen (scroll_x=%d)", a.num(0), a.num(1), vs.xstart));
		return;
	}
	injectClick(sx, sy, a.has(2));
	JsonWriter w;
	reply(xy(w, sx, sy));
}

void AgentBridge::cmdClickObject(const BridgeArgs &a) {
	Common::String err;
	int x, y;
	if (!objectScreenCenter(a.num(0), x, y, err)) {
		replyError(err);
		return;
	}
	injectClick(x, y, a.has(1));
	JsonWriter w;
	reply(xy(w, x, y));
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
	JsonWriter w;
	reply(xy(w, x, y));
}

void AgentBridge::cmdKey(const BridgeArgs &a) {
	Common::String err;
	if (injectKey(a.str(0), err))
		reply();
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
	JsonWriter w;
	reply(w.beginObject().field("var", n).field("value", (int)_vm->_scummVars[n]).endObject());
}

void AgentBridge::replyBitVar(int n) {
	JsonWriter w;
	reply(w.beginObject().field("bitvar", n).field("value", (_vm->_bitVars[n >> 3] >> (n & 7)) & 1).endObject());
}

// Objects keep their state, owner and classes in tables the engine holds
// for every object, whichever room it is in: what a story changes in a room
// the player isn't in can be read there.
void AgentBridge::cmdObject(const BridgeArgs &a) {
	const int obj = a.num(0);
	if (obj < _vm->_numActors || obj >= _vm->_numGlobalObjects) {
		replyError(Common::String::format("object %d out of range (%d..%d)", obj, _vm->_numActors,
		                                  _vm->_numGlobalObjects - 1));
		return;
	}
	JsonWriter w;
	w.beginObject().field("id", obj).field("state", (int)_vm->getState(obj)).field("owner", _vm->getOwner(obj))
		.key("classes");
	writeClasses(w, obj);
	reply(w.endObject());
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

void AgentBridge::cmdRegion(const BridgeArgs &a) {
	Common::String err;
	JsonWriter w;
	w.beginObject();
	int x = a.num(0), y = a.num(1);
	const ShownScreen *shown = nullptr;
	if (!duringArgs(a, 5, a.has(4), err) || (a.has(5) && !(shown = effectStep(a.str(6), a.num(7), err)))) {
		replyError("region: " + err);
		return;
	}
	if (a.has(4) && !roomToScreen(_vm, x, y, a.num(2), a.num(3), err)) {
		replyError(err);
		return;
	}
	if (writeRegion(w, x, y, a.num(2), a.num(3), err, shown))
		reply(w.endObject());
	else
		replyError(err);
}

void AgentBridge::cmdSounds(const BridgeArgs &) {
	JsonWriter w;
	w.beginObject().key("sounds");
	writeSounds(w);
	w.field("music_driver", musicDriver()).key("voice");
	writeVoice(w);
	reply(w.endObject());
}

void AgentBridge::cmdAudio(const BridgeArgs &a) {
	Common::String err;
	JsonWriter w;
	w.beginObject();
	if (writeAudio(w, a.num(0, 1), err))
		reply(w.endObject());
	else
		replyError(err);
}

void AgentBridge::cmdRecord(const BridgeArgs &a) {
	Common::String err;
	JsonWriter w;
	w.beginObject();
	if (a.str(0) == "start") {
		if (!a.has(1)) {
			replyError("record start needs the path of the WAV file to write");
			return;
		}
		if (startRecording(a.str(1), err))
			reply(w.field("path", a.str(1)).field("samples", 0).field("rate", g_system->getMixer()->getOutputRate())
				.field("ms", 0).endObject());
		else
			replyError(err);
	} else if (stopRecording(w, err)) {
		reply(w.endObject());
	} else {
		replyError(err);
	}
}

// Save and load go through the engine's own requests, as its menu does, and
// complete during the next frame; frameBoundary() replies then.
static const int kMaxSaveSlot = 99; // 0 is the engine's autosave, 100 its temporary state

void AgentBridge::cmdSave(const BridgeArgs &a) {
	const int slot = a.num(0);
	if (slot < 1 || slot > kMaxSaveSlot) {
		replyError(Common::String::format("slot %d: slots are 1-%d", slot, kMaxSaveSlot));
		return;
	}
	if (a.str(1).size() >= 32) {
		replyError("the name of a save has at most 31 characters");
		return;
	}
	_vm->requestSave(slot, a.has(1) ? a.str(1) : Common::String::format("slot %d", slot));
	_saveLoadAsked = 1;
	_saveLoadSlot = slot;
	_saveLoadDone = false;
	_budget = 2;
	_pending = kPendingSaveLoad;
}

void AgentBridge::cmdLoad(const BridgeArgs &a) {
	const int slot = a.num(0);
	if (slot < 1 || slot > kMaxSaveSlot) {
		replyError(Common::String::format("slot %d: slots are 1-%d", slot, kMaxSaveSlot));
		return;
	}
	_vm->requestLoad(slot);
	_saveLoadAsked = 2;
	_saveLoadSlot = slot;
	_saveLoadDone = false;
	_budget = 2;
	_pending = kPendingSaveLoad;
}

void AgentBridge::cmdSeed(const BridgeArgs &a) {
	_vm->_rnd.setSeed(a.num(0));
	JsonWriter w;
	reply(w.beginObject().field("seed", a.num(0)).endObject());
}

} // End of namespace Scumm
