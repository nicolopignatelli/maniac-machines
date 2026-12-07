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

/* What is heard: which sounds play, and the mixed output.
 *
 * Sounds: the engine tells the observer when a script starts or stops one
 * (onSoundStart, onSoundStop); after each frame the bridge reports those as
 * events and asks the engine which sounds still run, so a sound that ended
 * by itself is reported too.
 *
 * Output: with SCUMM_AGENT_MIXER=manual the backend opens no audio device
 * and the bridge mixes, after each frame, as many samples as the frame
 * lasts in game time (VAR_TIMER_NEXT ticks of 1/60 s). Sound then advances
 * with the game, not the wall clock: the same on every run however fast it
 * is stepped. The bridge measures what it mixes (`audio`) and can write it
 * to a WAV file (`record`).
 */

#define FORBIDDEN_SYMBOL_ALLOW_ALL

#include <errno.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "audio/mididrv.h"
#include "audio/mixer_intern.h"
#include "common/endian.h"
#include "common/system.h"

#include "scumm/agent_bridge/agent_bridge.h"
#include "scumm/agent_bridge/bridge_json.h"
#include "scumm/resource.h"
#include "scumm/scumm.h"
#include "scumm/sound.h"

namespace Scumm {

static const uint kAudioHistory = 3600; // frames of output measurements kept for `audio`
static const uint64 kFnvBasis = 14695981039346656037ULL;
static const uint64 kFnvPrime = 1099511628211ULL;

void AgentBridge::initSound() {
	const char *mixer = getenv("SCUMM_AGENT_MIXER");
	_manualMixer = mixer && !strcmp(mixer, "manual");
	// Speech: the engine times a speaker's mouth by its own clock, a timer
	// that counts 1/60 s of real time. When the bridge feeds the mixer, it
	// advances that clock too, by each frame's game time (mixFrame).
	if (_manualMixer)
		_vm->_sound->stopSpeechTimer();
}

void AgentBridge::onSoundStart(int sound) {
	if (sound > 0)
		_soundLog.push_back(sound);
}

void AgentBridge::onSoundStop(int sound) {
	_soundLog.push_back(-sound); // 0: every sound
}

// What kind of sound a resource holds, from the chunk the engine kept of it
// (Sound::triggerSound picks how to play it by the same tag).
const char *AgentBridge::soundKind(int sound) const {
	if (sound <= 0 || sound >= _vm->_numSounds || !_vm->_res->isResourceLoaded(rtSound, sound))
		return "unknown";
	const byte *ptr = _vm->_res->_types[rtSound][sound]._address;
	switch (READ_BE_UINT32(ptr)) {
	case MKTAG('S', 'B', 'L', ' '):
		return "effect";
	case MKTAG('M', 'I', 'D', 'I'):
	case MKTAG('A', 'D', 'L', ' '):
	case MKTAG('R', 'O', 'L', ' '):
	case MKTAG('G', 'M', 'D', ' '):
		return "music";
	default:
		return "unknown";
	}
}

void AgentBridge::pushSoundEvent(int sound, const char *action) {
	JsonWriter w;
	w.beginObject().field("type", "sound").field("frame", _frame).field("sound", sound)
		.field("kind", soundKind(sound)).field("action", action).endObject();
	pushEvent(w);
}

int AgentBridge::findSound(int sound) const {
	for (uint i = 0; i < _sounds.size(); i++)
		if (_sounds[i].id == sound)
			return i;
	return -1;
}

// After a frame: report what scripts started and stopped during it, in
// order, then which sounds ended by themselves (or started some other way,
// such as music resumed by loading a game).
void AgentBridge::updateSounds() {
	for (uint i = 0; i < _soundLog.size(); i++) {
		const int s = _soundLog[i];
		if (s > 0) {
			pushSoundEvent(s, "start");
			const int at = findSound(s);
			PlayingSound p = {s, _frame, at >= 0 ? _sounds[at].plays + 1 : 1};
			if (at >= 0)
				_sounds.remove_at(at);
			_sounds.push_back(p);
		} else if (s == 0) {
			for (uint j = 0; j < _sounds.size(); j++)
				pushSoundEvent(_sounds[j].id, "stop");
			_sounds.clear();
		} else {
			const int at = findSound(-s);
			if (at >= 0) {
				pushSoundEvent(-s, "stop");
				_sounds.remove_at(at);
			}
		}
	}
	_soundLog.clear();

	for (uint i = 0; i < _sounds.size();) {
		if (_vm->_sound->isSoundRunning(_sounds[i].id)) {
			i++;
		} else {
			pushSoundEvent(_sounds[i].id, "end");
			_sounds.remove_at(i);
		}
	}
	for (int s = 1; s < _vm->_numSounds; s++) {
		if (findSound(s) < 0 && _vm->_sound->isSoundRunning(s)) {
			pushSoundEvent(s, "start");
			PlayingSound p = {s, _frame, 1};
			_sounds.push_back(p);
		}
	}
}

// The device music plays on, as the engine picked it: "adlib", "fluidsynth"
// (General MIDI), ...; "none" before the engine set music up.
Common::String AgentBridge::musicDriver() const {
	if (!_vm->_musicDevice)
		return "none";
	return MidiDriver::getDeviceString(_vm->_musicDevice, MidiDriver::kDriverId);
}

void AgentBridge::writeSounds(JsonWriter &w) const {
	w.beginArray();
	for (uint i = 0; i < _sounds.size(); i++) {
		const PlayingSound &p = _sounds[i];
		w.beginObject().field("id", p.id).field("kind", soundKind(p.id)).field("since", p.since)
			.field("frames", _frame - p.since + 1).field("plays", p.plays).endObject();
	}
	w.endArray();
}

// ---------------------------------------------------------------------------
// Voices

// A talk with a voice queues it (onTalk); the engine plays it on the speech
// channel, stopping the one before (stopTalk), and the voice ends when the
// channel falls silent.
void AgentBridge::updateVoice() {
	const bool playing = _vm->_sound->speechIsPlaying();
	if (_voiceQueued >= 0 && playing) {
		if (_voice >= 0)
			pushVoiceEvent("end");
		_voice = _voiceQueued;
		_voiceActor = _voiceQueuedActor;
		_voiceSince = _frame;
		_voiceQueued = -1;
		pushVoiceEvent("start");
	} else if (!playing && _voice >= 0) {
		pushVoiceEvent("end");
		_voice = -1;
	}
	// A line without a voice, or one cut short before it played.
	if (!_vm->_haveMsg && !playing)
		_voiceQueued = -1;
}

void AgentBridge::pushVoiceEvent(const char *action) {
	JsonWriter w;
	w.beginObject().field("type", "voice").field("frame", _frame).field("voice", _voice)
		.field("actor", _voiceActor).field("action", action).endObject();
	pushEvent(w);
}

void AgentBridge::writeVoice(JsonWriter &w) const {
	if (_voice < 0) {
		w.null();
		return;
	}
	w.beginObject().field("voice", _voice).field("actor", _voiceActor).field("since", _voiceSince)
		.field("frames", _frame - _voiceSince + 1).endObject();
}

// ---------------------------------------------------------------------------
// Output

// Mix the frame that just ran: its length in game time, as a whole number
// of samples (the remainder carries over, so the total never drifts).
void AgentBridge::mixFrame() {
	if (!_manualMixer || _frameTicks <= 0)
		return;
	Audio::MixerImpl *mixer = static_cast<Audio::MixerImpl *>(g_system->getMixer());
	const uint rate = mixer->getOutputRate();
	_ticksMixed += _frameTicks;
	const uint64 total = _ticksMixed * rate / 60;
	const uint n = (uint)(total - _samplesMixed);
	_samplesMixed = total;
	for (int t = 0; t < _frameTicks; t++)
		_vm->_sound->incrementSpeechTimer();
	_frameTicks = 0;

	_mixBuffer.resize(n * 2);
	if (n)
		mixer->mixCallback((byte *)&_mixBuffer[0], n * 4); // stereo, 16-bit, native endian

	AudioFrame f;
	f.frame = _frame;
	f.samples = n;
	f.peak = 0;
	f.squares = 0;
	uint64 digest = kFnvBasis;
	for (uint i = 0; i < n * 2; i++) {
		const int v = _mixBuffer[i];
		const int mag = v < 0 ? -v : v;
		if (mag > f.peak)
			f.peak = mag;
		f.squares += (uint64)(v * v);
		const uint16 u = (uint16)v; // little-endian bytes, whatever the host
		digest = (digest ^ (u & 0xFF)) * kFnvPrime;
		digest = (digest ^ (u >> 8)) * kFnvPrime;
	}
	f.digest = digest;
	if (_audioFrames.empty())
		_audioFrames.resize(kAudioHistory);
	_audioFrames[_audioNext] = f;
	_audioNext = (_audioNext + 1) % kAudioHistory;
	_audioCount = MIN(_audioCount + 1, kAudioHistory);

	if (_record && n)
		writeRecording(n);
}

bool AgentBridge::writeAudio(JsonWriter &w, int frames, Common::String &err) const {
	if (!_manualMixer) {
		err = "the bridge only measures sound it mixes itself: start the engine with "
			"SCUMM_AGENT_MIXER=manual (maniac start does, for stepped sessions)";
		return false;
	}
	if (frames < 1 || frames > (int)kAudioHistory) {
		err = Common::String::format("frames: 1-%u", kAudioHistory);
		return false;
	}
	const uint have = MIN<uint>(frames, _audioCount);
	uint64 samples = 0, squares = 0, digest = kFnvBasis;
	int peak = 0;
	for (uint i = 0; i < have; i++) { // oldest first
		const AudioFrame &f = _audioFrames[(_audioNext + kAudioHistory - have + i) % kAudioHistory];
		samples += f.samples;
		squares += f.squares;
		peak = MAX(peak, f.peak);
		for (int b = 0; b < 64; b += 8)
			digest = (digest ^ ((f.digest >> b) & 0xFF)) * kFnvPrime;
	}
	const uint rate = g_system->getMixer()->getOutputRate();
	// Root mean square over both channels, in sample units (0-32767).
	const uint rms = samples ? (uint)(sqrt((double)squares / (double)(samples * 2)) + 0.5) : 0;
	w.field("frames", have).field("samples", (uint)samples).field("rate", rate)
		.field("ms", rate ? (uint)(samples * 1000 / rate) : 0u)
		.field("peak", peak).field("rms", rms).field("silent", peak == 0)
		.field("digest", Common::String::format("%08x%08x", (uint32)(digest >> 32), (uint32)digest));
	return true;
}

// ---------------------------------------------------------------------------
// Recording: a 16-bit stereo WAV file of everything mixed while it runs.

struct AgentBridge::Recording {
	FILE *file;
	Common::String path, error;
	uint32 samples;
};

static void putLE32(byte *p, uint32 v) { WRITE_LE_UINT32(p, v); }
static void putLE16(byte *p, uint16 v) { WRITE_LE_UINT16(p, v); }

static void wavHeader(byte *h, uint rate, uint32 dataBytes) {
	memcpy(h, "RIFF", 4);
	putLE32(h + 4, 36 + dataBytes);
	memcpy(h + 8, "WAVEfmt ", 8);
	putLE32(h + 16, 16);       // fmt chunk size
	putLE16(h + 20, 1);        // PCM
	putLE16(h + 22, 2);        // channels
	putLE32(h + 24, rate);
	putLE32(h + 28, rate * 4); // bytes per second
	putLE16(h + 32, 4);        // bytes per sample frame
	putLE16(h + 34, 16);       // bits per sample
	memcpy(h + 36, "data", 4);
	putLE32(h + 40, dataBytes);
}

bool AgentBridge::startRecording(const Common::String &path, Common::String &err) {
	if (!_manualMixer) {
		err = "the bridge only records sound it mixes itself (SCUMM_AGENT_MIXER=manual)";
		return false;
	}
	if (_record) {
		err = Common::String::format("already recording to %s", _record->path.c_str());
		return false;
	}
	FILE *f = fopen(path.c_str(), "wb");
	if (!f) {
		err = Common::String::format("cannot write %s: %s", path.c_str(), strerror(errno));
		return false;
	}
	byte h[44];
	wavHeader(h, g_system->getMixer()->getOutputRate(), 0);
	if (fwrite(h, 1, sizeof(h), f) != sizeof(h)) {
		err = Common::String::format("cannot write %s: %s", path.c_str(), strerror(errno));
		fclose(f);
		return false;
	}
	_record = new Recording();
	_record->file = f;
	_record->path = path;
	_record->samples = 0;
	return true;
}

void AgentBridge::writeRecording(uint n) {
	Common::Array<byte> bytes;
	bytes.resize(n * 4);
	for (uint i = 0; i < n * 2; i++)
		WRITE_LE_UINT16(&bytes[i * 2], (uint16)_mixBuffer[i]);
	if (_record->error.empty() && fwrite(&bytes[0], 1, bytes.size(), _record->file) != bytes.size())
		_record->error = strerror(errno);
	_record->samples += n;
}

bool AgentBridge::stopRecording(JsonWriter &w, Common::String &err) {
	if (!_record) {
		err = "not recording";
		return false;
	}
	const uint rate = g_system->getMixer()->getOutputRate();
	byte h[44];
	Recording *r = _record;
	_record = nullptr;
	wavHeader(h, rate, r->samples * 4);
	bool ok = r->error.empty() && fseek(r->file, 0, SEEK_SET) == 0 && fwrite(h, 1, sizeof(h), r->file) == sizeof(h);
	if (!ok && r->error.empty())
		r->error = strerror(errno);
	if (fclose(r->file) != 0 && r->error.empty()) {
		r->error = strerror(errno);
		ok = false;
	}
	if (ok)
		w.field("path", r->path).field("samples", r->samples).field("rate", rate)
			.field("ms", rate ? (uint)((uint64)r->samples * 1000 / rate) : 0u);
	else
		err = Common::String::format("cannot write %s: %s", r->path.c_str(), r->error.c_str());
	delete r;
	return ok;
}

} // End of namespace Scumm
