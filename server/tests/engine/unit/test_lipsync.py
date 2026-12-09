# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.engine.resources.lipsync: when the mouth is open, and the times the
engine reads."""

import unittest

from maniac.engine.resources import lipsync, sound
from maniac.engine.resources.lipsync import ENGINE_LEAD, MAX_TIMES, TICKS

RATE = 22050


def engine_mouth_open(times: list[int], pos: int) -> bool:
    """Sound::isMouthSyncOff of a v6 talkie, inverted: whether the mouth is
    open at speech clock `pos`, given a voice's mouth times."""
    off = True
    for t in [*times, 0xFFFF]:
        off = not off
        if t == 0xFFFF or not pos + 10 > t:
            break
    return not off



def hum(*parts) -> sound.Wave:
    """Syllables and pauses, in seconds: (sound, 0.3), (silence, 0.2), ..."""
    w = sound.silence(0.0, RATE)
    for loud, seconds in parts:
        w = w + (sound.tone(140, seconds, shape="triangle", rate=RATE).gain(0.7) if loud
                 else sound.silence(seconds, RATE))
    return w


class MouthTest(unittest.TestCase):
    def test_open_while_loud(self):
        # 0.3 s is 18 ticks of 1/60 s.
        self.assertEqual(lipsync.mouth(hum((1, 0.3), (0, 0.2), (1, 0.3))), [(0, 18), (30, 48)])
        self.assertEqual(lipsync.mouth(hum((0, 0.1), (1, 0.3))), [(6, 24)])
        self.assertEqual(lipsync.mouth(sound.silence(0.5, RATE)), [])

    def test_too_short_to_see_is_smoothed(self):
        # A 2-tick gap stays open; a 2-tick blip stays closed.
        self.assertEqual(lipsync.mouth(hum((1, 0.3), (0, 2 / TICKS), (1, 0.3))), [(0, 38)])
        self.assertEqual(lipsync.mouth(hum((1, 0.3), (0, 0.3), (1, 2 / TICKS))), [(0, 18)])


class SyncTimesTest(unittest.TestCase):
    def assertMouth(self, opens, ticks):
        times = lipsync.sync_times(opens, ticks)
        for pos in range(ticks):
            want = any(a <= pos < b for a, b in opens)
            self.assertEqual(engine_mouth_open(times, pos), want, f"tick {pos} of {opens}: times {times}")
        return times

    def test_the_engine_opens_and_closes_the_mouth_on_time(self):
        self.assertEqual(self.assertMouth([(0, 18), (30, 48)], 48), [18 + ENGINE_LEAD, 30 + ENGINE_LEAD])
        self.assertMouth([(5, 20), (30, 40)], 60)       # quiet at first, then after the last
        self.assertMouth([], 30)                         # never loud: closed throughout
        self.assertMouth([(0, 30)], 30)                  # open until the voice ends

    def test_no_more_times_than_the_engine_keeps(self):
        opens = [(10 * i, 10 * i + 6 + i % 3) for i in range(40)]
        times = lipsync.sync_times(opens, 400)
        self.assertLessEqual(len(times), MAX_TIMES)
        # The shortest gaps were closed first: every mouth opening is still there, longer.
        merged_open = [p for p in range(400) if engine_mouth_open(times, p)]
        self.assertTrue(all(engine_mouth_open(times, a) for a, _ in opens))
        self.assertGreater(len(merged_open), sum(b - a for a, b in opens))


if __name__ == "__main__":
    unittest.main()
