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

/* The bridge's commands: the one list the dispatcher and `help` (which tells
 * clients each command's arguments, reply fields and what it does) read.
 * This is the command reference: docs/bridge-protocol.md explains the
 * protocol around it and points here.
 *
 * BRIDGE_COMMAND(name, handler, arguments, reply fields, description)
 *
 * Arguments, space separated: NAME:kind is required, [NAME:kind] optional,
 * [word] an optional literal word. Kinds: int; object, verb, var, bitvar
 * (numbers the server can also take as names); path; key; text (quote it
 * if it has spaces); or a|b|c, one of those words.
 */

BRIDGE_COMMAND(ping, cmdPing, "", "pong", "Checks the connection.")
BRIDGE_COMMAND(help, cmdHelp, "", "protocol commands", "The protocol version and every command, with its arguments and reply fields.")
BRIDGE_COMMAND(quit, cmdQuit, "", "", "Ends the game.")
BRIDGE_COMMAND(mode, cmdMode, "MODE:stepped|realtime", "mode", "Stepped: the game only advances on step and wait_idle. Realtime: it runs at normal speed.")
BRIDGE_COMMAND(step, cmdStep, "[N:int]", "", "Runs N frames (default 1); replies after the last one.")
BRIDGE_COMMAND(wait_idle, cmdWaitIdle, "[MAX:int]", "idle", "Runs frames until the game waits for the player for 2 frames in a row, or MAX frames pass (default 600; idle false).")
BRIDGE_COMMAND(state, cmdState, "", "mode room ego screen camera mouse flags actors objects verbs inventory text sounds music_driver voice cycles transitions", "Full snapshot.")
BRIDGE_COMMAND(actors, cmdActors, "", "actors", "Actors with a costume or in the current room.")
BRIDGE_COMMAND(objects, cmdObjects, "", "objects", "Objects of the current room.")
BRIDGE_COMMAND(verbs, cmdVerbs, "", "verbs", "Verbs, with their text as drawn.")
BRIDGE_COMMAND(inventory, cmdInventory, "", "inventory", "Objects owned by actors.")
BRIDGE_COMMAND(scripts, cmdScripts, "", "scripts", "Running script slots.")
BRIDGE_COMMAND(events, cmdEvents, "", "events", "Drains the event log. Every event has a type and a frame: talk (actor, actor_name, text; actor -1 for text not tied to an actor; voice when the line is spoken aloud), print (slot, text: text drawn onto the screen), room (room), save and load (slot, ok, file: every one, also a player's from the menu), sound (sound, kind, action: start, stop or end), voice (voice, actor, action: start or end), transition (phase, effect, name, steps: a screen effect ran), warning (text: the engine let a script do something wrong; those from before the client connected are kept for it).")
BRIDGE_COMMAND(text, cmdText, "", "text", "Text in the room view.")
BRIDGE_COMMAND(pixel, cmdPixel, "X:int Y:int [room] [during] [PHASE:leave|enter] [STEP:int]", "x y index rgb layer", "What is on screen at a point (screen coordinates; room coordinates with room, when shown) and the layer that drew it. With during, what was shown at a step of the last screen effect of a phase (no layer).")
BRIDGE_COMMAND(region, cmdRegion, "X:int Y:int W:int H:int [room] [during] [PHASE:leave|enter] [STEP:int]", "x y w h pixels layers tinted actors objects indices brightness digest", "What is on screen in a rectangle (screen coordinates; room coordinates with room, when all of it is shown): pixels per layer, tinted by translucent actors, per actor, object and palette index; brightness, and a digest of the colours shown. With during, what was shown at a step of the last screen effect of a phase (no layers, tinted, actors or objects).")
BRIDGE_COMMAND(palette, cmdPalette, "", "palette shadow cycles", "The colours in use, the shadow table, and the room's colour cycles.")
BRIDGE_COMMAND(sounds, cmdSounds, "", "sounds music_driver voice", "The sounds playing: effects and music, since which frame; the device music plays on; and the voice playing.")
BRIDGE_COMMAND(audio, cmdAudio, "[FRAMES:int]", "frames samples rate ms peak rms silent digest", "The sound mixed during the last FRAMES frames (default 1, at most 3600): peak and RMS level, whether it was silent, a digest of the samples. Only when the bridge mixes the sound itself (stepped sessions).")
BRIDGE_COMMAND(record, cmdRecord, "ACTION:start|stop [PATH:path]", "path samples rate ms", "Starts writing everything mixed from now on to a WAV file at PATH (16-bit stereo), or stops and finishes the file. Only when the bridge mixes the sound itself (stepped sessions).")
BRIDGE_COMMAND(screenshot, cmdScreenshot, "PATH:path [cursor]", "path", "Writes the current frame as an RGB PNG at native resolution; with cursor, the mouse pointer drawn on it where the player sees it (when it is shown).")
BRIDGE_COMMAND(mouse, cmdMouse, "X:int Y:int", "x y", "Queues a pointer move (screen coordinates).")
BRIDGE_COMMAND(click, cmdClick, "X:int Y:int [right]", "x y", "Queues a move, then a press and release on the next frame.")
BRIDGE_COMMAND(click_room, cmdClickRoom, "X:int Y:int [right]", "x y", "Like click, in room coordinates.")
BRIDGE_COMMAND(click_object, cmdClickObject, "ID:object [right]", "x y", "Clicks the centre of an object or an actor's body, when it is on screen; an object not in the room (an inventory item) where a visible verb shows its picture. Errors when it is neither, or off screen.")
BRIDGE_COMMAND(click_verb, cmdClickVerb, "ID:verb", "x y", "Clicks the centre of a visible verb.")
BRIDGE_COMMAND(key, cmdKey, "KEY:key", "", "Queues a key press: a character, or esc enter space tab backspace f1..f12.")
BRIDGE_COMMAND(object, cmdObject, "ID:object", "id state owner classes", "An object's state, owner and classes from the engine's tables for all objects: any object, in any room.")
BRIDGE_COMMAND(var, cmdVar, "N:var", "var value", "Reads a global variable.")
BRIDGE_COMMAND(setvar, cmdSetVar, "N:var V:int", "var value", "Sets a global variable.")
BRIDGE_COMMAND(bitvar, cmdBitVar, "N:bitvar", "bitvar value", "Reads a bit variable.")
BRIDGE_COMMAND(setbitvar, cmdSetBitVar, "N:bitvar V:int", "bitvar value", "Sets a bit variable.")
BRIDGE_COMMAND(seed, cmdSeed, "N:int", "seed", "Reseeds the engine's random numbers.")
BRIDGE_COMMAND(save, cmdSave, "SLOT:int [NAME:text]", "slot file", "Saves the game in a slot (1-99) at the next frame, the way the engine's menu does, and replies once it is written; NAME (at most 31 characters) is its description.")
BRIDGE_COMMAND(load, cmdLoad, "SLOT:int", "slot file", "Loads the game saved in a slot at the next frame. Queued input is dropped, and what earlier frames drew is forgotten.")
