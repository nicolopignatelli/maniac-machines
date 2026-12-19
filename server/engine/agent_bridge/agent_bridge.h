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
 * what is on screen and what is heard, take screenshots and collect events.
 *
 * Configured by the environment (maniac start sets it):
 *   SCUMM_AGENT_SOCKET   the Unix socket to listen on (at most 103 bytes);
 *                        the bridge is enabled only when it is set
 *   SCUMM_AGENT_START    stepped (the default) or realtime
 *   SCUMM_AGENT_MIXER    manual: the backend opens no audio device and the
 *                        bridge mixes each frame's sound (bridge_sound.cpp)
 * Protocol: one text command per line in, one JSON object per line out.
 * See docs/bridge-protocol.md in the Maniac Machines repository; the
 * commands are in agent_bridge_commands.h.
 *
 * The engine sees it as an EngineObserver (engines/scumm/observer.h). Its
 * code is split by job:
 *   agent_bridge.cpp     lifetime, the frame loop, time control, idleness, events
 *   bridge_transport.cpp the socket: clients, lines in, JSON out
 *   bridge_commands.cpp  commands (declared in agent_bridge_commands.h)
 *   bridge_state.cpp     game state: actors, objects, verbs, inventory, scripts
 *   bridge_screen.cpp    what is on screen: layers, pixels, text, palette
 *   bridge_input.cpp     input injected as a player's
 *   bridge_sound.cpp     what is heard: sounds playing, the mixed output
 *   bridge_png.cpp       screenshots
 */

#ifndef SCUMM_AGENT_BRIDGE_H
#define SCUMM_AGENT_BRIDGE_H

#include "common/array.h"
#include "common/events.h"
#include "common/str.h"
#include "common/scummsys.h"

#include "scumm/observer.h"

namespace Scumm {

class ScummEngine;
class Actor;
class JsonWriter;

/** The arguments of one command, checked against its declaration. */
struct BridgeArgs {
	Common::Array<Common::String> values; ///< per declared argument, "" when absent
	Common::Array<bool> present;
	bool has(uint i) const { return i < present.size() && present[i]; }
	const Common::String &str(uint i) const { return values[i]; }
	/** A number argument (the dispatcher checked it parses), or dflt if absent. */
	int num(uint i, int dflt = 0) const;
};

/** The protocol version, sent in `hello` and `help`; clients check it. */
enum { kBridgeProtocol = 11 };

class AgentBridge : public EngineObserver {
public:
	/** Returns nullptr unless SCUMM_AGENT_SOCKET is set. */
	static AgentBridge *createFromEnvironment(ScummEngine *vm);
	/**
	 * If SCUMM_AGENT_SOCKET is set, take over error and warning reporting
	 * from here on: errors end the process instead of opening the debugger,
	 * and warnings are kept until a bridge can report them as events.
	 */
	static void installHandlersFromEnvironment();
	~AgentBridge() override;

	// EngineObserver
	void frameBoundary() override;
	bool skipFrameDelay() const override { return _stepped; }
	void onTalk(int actor, const byte *text) override;
	void onPrint(int slot, const byte *text) override;
	void onRoomEntered(int room) override;
	bool onSaveLoad(bool save, int slot, bool success, const Common::String &file) override;
	void onSoundStart(int sound) override;
	void onSoundStop(int sound) override;
	void onColorCycle(int cycle) override;
	void onScreenEffect(bool enter, int effect) override;
	void onScreenEffectStep() override;
	void onScreenEffectEnd() override;

	void onWarning(const char *msg);
	void onFatalError(const char *msg);

	/** The screen as shown at a step of a screen effect: palette indices, and the palette. */
	struct ShownScreen {
		int w = 0, h = 0;
		Common::Array<byte> pixels;
		byte palette[256 * 3];
	};

private:
	enum Pending { kPendingNone, kPendingStep, kPendingIdle, kPendingSaveLoad };

	AgentBridge(ScummEngine *vm, int listenFd, const Common::String &path, bool stepped);

	// agent_bridge.cpp: time and idleness
	/** Release the next queued input action and account for one engine frame. */
	void letFrameRun();
	void queueAction(const Common::Array<Common::Event> &events);
	bool isIdle() const;
	Actor *ego() const;
	/** Forget what earlier draws put on screen (a game was loaded). */
	void forgetDraws();
	/** After a frame: whether the camera moved during it. */
	void updateCamera();
	/** The camera moved during the last frame or still has somewhere to go. */
	bool cameraMoving() const;

	// bridge_transport.cpp
	void acceptClient(int timeoutMs);
	bool readCommands(int timeoutMs);
	void dropClient();
	void send(const Common::String &line);
	/** Reply to the current command: ok, the frame, and the fields of `fields` (an object). */
	void reply(const JsonWriter &fields);
	void reply();
	void replyError(const Common::String &msg);
	/** Add an event (an object) to the log the `events` command drains. */
	void pushEvent(JsonWriter &event);

	// bridge_commands.cpp
	void execute(const Common::String &line);
#define BRIDGE_COMMAND(name, handler, args, reply, about) void handler(const BridgeArgs &a);
#include "scumm/agent_bridge/agent_bridge_commands.h"
#undef BRIDGE_COMMAND
	struct CommandSpec {
		const char *name;
		void (AgentBridge::*handler)(const BridgeArgs &);
		const char *args, *reply, *about;
	};
	static const CommandSpec *commands(uint &count);
	void writeHelp(JsonWriter &w) const;
	bool checkVar(int n);
	bool checkBitVar(int n);
	void replyVar(int n);
	void replyBitVar(int n);

	// bridge_state.cpp: each writes one value (or, writeState, the fields of an object)
	void writeState(JsonWriter &w) const;
	void writeActors(JsonWriter &w) const;
	void writeObjects(JsonWriter &w) const;
	void writeVerbs(JsonWriter &w) const;
	void writeInventory(JsonWriter &w) const;
	void writeScripts(JsonWriter &w) const;
	void writeCamera(JsonWriter &w) const;
	Common::String objectName(int obj) const;
	/** The classes (1-32) an object or actor is in, as an array. */
	void writeClasses(JsonWriter &w, int obj) const;

	// bridge_screen.cpp: what is on screen, layer by layer (screen coordinates)
	bool actorDrawn(const Actor *a) const;
	bool actorCovers(const Actor *a, int sx, int sy) const;
	/** The topmost opaque actor drawn after draw number `above`; translucent ones in `tints`. */
	const Actor *actorAt(int sx, int sy, Common::Array<int> *tints, uint32 above) const;
	/** Text colour per screen pixel, -1 for none; rebuilt once per frame. */
	const Common::Array<int16> &textMask() const;
	bool textAt(int sx, int sy) const;
	bool objectDrawn(int index) const;
	int objectAt(int sx, int sy) const;
	void writeActorDraw(JsonWriter &w, const Actor *a) const;
	void writeText(JsonWriter &w) const;
	enum Layer { kLayerBackground, kLayerObject, kLayerActor, kLayerText, kLayerVerbs, kLayerCount };
	/** The topmost layer at an on-screen point; `who` is its actor, object or verb (0 if none). */
	Layer layerAt(int sx, int sy, int &who, Common::Array<int> *tints) const;
	/** A point or a rectangle as shown now or, with `shown`, at a screen effect's step:
	 *  then without the layers, which belong to what is drawn now. */
	bool writePixel(JsonWriter &w, int sx, int sy, Common::String &err, const ShownScreen *shown = nullptr) const;
	bool writeRegion(JsonWriter &w, int x, int y, int width, int height, Common::String &err,
		const ShownScreen *shown = nullptr) const;
	/** The screen as shown now (false on a true-colour screen). */
	bool grabShownScreen(ShownScreen &out) const;
	/** The step (from 1) of the last screen effect of a phase ("leave" or "enter"), or an error. */
	const ShownScreen *effectStep(const Common::String &phase, int step, Common::String &err) const;
	/** The last screen effect of each phase, as an object. */
	void writeTransitions(JsonWriter &w) const;
	void writeTransition(JsonWriter &w, int phase) const;
	void writePalette(JsonWriter &w) const;
	/** The room's colour cycles, as an array. */
	void writeCycles(JsonWriter &w) const;

	// bridge_input.cpp
	void injectMouse(int x, int y);
	void injectClick(int x, int y, bool right);
	bool injectKey(const Common::String &name, Common::String &err);
	bool objectScreenCenter(int obj, int &x, int &y, Common::String &err) const;
	/** Where click_object clicks an object or actor of the current room
	 *  (screen coordinates, maybe off screen); false if it is not in the room. */
	bool roomThingCenter(int obj, int &x, int &y) const;
	/** Whether a screen point is in the room view as shown. */
	bool inRoomView(int sx, int sy) const;

	// bridge_sound.cpp
	void initSound();
	/** After a frame: sound events, and which sounds still play. */
	void updateSounds();
	/** After a frame: mix its sound (when the bridge feeds the mixer). */
	void mixFrame();
	const char *soundKind(int sound) const;
	void pushSoundEvent(int sound, const char *action);
	int findSound(int sound) const;
	void writeSounds(JsonWriter &w) const;
	/** After a frame: whether a voice started or ended. */
	void updateVoice();
	void pushVoiceEvent(const char *action);
	void writeVoice(JsonWriter &w) const;
	Common::String musicDriver() const;
	bool writeAudio(JsonWriter &w, int frames, Common::String &err) const;
	bool startRecording(const Common::String &path, Common::String &err);
	void writeRecording(uint samples);
	bool stopRecording(JsonWriter &w, Common::String &err);

	// bridge_png.cpp
	bool screenshot(const Common::String &path, Common::String &err, bool withCursor = false);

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

	/** A save or load the bridge asked for: 1 save, 2 load, 0 none; then its outcome. */
	int _saveLoadAsked = 0;
	int _saveLoadSlot = 0;
	bool _saveLoadDone = false, _saveLoadOk = false;
	Common::String _saveLoadFile;

	Common::Array<Common::String> _events;

	/** The camera's position after the last frame, and whether that frame moved it. */
	int _cameraLastX = -1;
	bool _cameraMoved = false;

	/** The frame _frame's sound was accounted for (mixed, its events sent). */
	uint32 _soundFrame = 0;
	/** What scripts did to sounds during the frame: N started, -N stopped, 0 all stopped. */
	Common::Array<int> _soundLog;
	struct PlayingSound {
		int id;
		uint32 since; ///< the frame it (last) started
		int plays;    ///< times started while it kept playing, 1 at first
	};
	Common::Array<PlayingSound> _sounds;
	/** The voice playing (its offset in the SOU file), who says it and since
	 *  when; -1 when none. A talk with a voice queues it until it plays. */
	int _voice = -1, _voiceActor = -1;
	uint32 _voiceSince = 0;
	int _voiceQueued = -1, _voiceQueuedActor = -1;
	/** The steps each colour cycle (1-16) took since the room was entered or a game loaded. */
	uint32 _cycleSteps[16] = {};
	/** The last screen effect of each phase (0 the room leaving, 1 appearing): the
	 *  effect a script chose (-1 none yet), the frame it ran in, and the
	 *  screen as shown at each of its steps. */
	struct ScreenEffectRecord {
		int effect = -1;
		uint32 frame = 0;
		Common::Array<ShownScreen> steps;
	};
	ScreenEffectRecord _screenEffects[2];
	int _screenEffectPhase = -1; ///< the phase of the effect running, -1 none
	/** SCUMM_AGENT_MIXER=manual: the bridge feeds the mixer, one frame at a time. */
	bool _manualMixer = false;
	int _frameTicks = 0; ///< length of the frame running, in 1/60 s
	uint64 _ticksMixed = 0, _samplesMixed = 0;
	Common::Array<int16> _mixBuffer;
	struct AudioFrame {
		uint32 frame, samples;
		int peak;
		uint64 squares, digest;
	};
	/** The last frames' measurements: a ring, _audioCount of them ending before _audioNext. */
	Common::Array<AudioFrame> _audioFrames;
	uint _audioNext = 0, _audioCount = 0;
	/** A WAV file being written (`record`); defined in bridge_sound.cpp. */
	struct Recording;
	Recording *_record = nullptr;
	/** Injected input, one action (e.g. move+press+release) released per frame. */
	Common::Array<Common::Array<Common::Event> > _inputQueue;
	mutable Common::Array<int16> _textMask;
	mutable uint32 _textMaskFrame = 0xFFFFFFFF;
};

} // End of namespace Scumm

#endif
