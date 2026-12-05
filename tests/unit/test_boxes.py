# SPDX-License-Identifier: GPL-3.0-or-later
"""maniac.assets.write_boxes: walkbox files for ScummC rooms."""

import glob
import struct
import tempfile
import unittest
from pathlib import Path

from maniac.assets import Box, box_matrix, write_boxes
from maniac.session import ROOT
from scumm_formats import read_box_file


class WalkboxFileTest(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.addCleanup(self.tmp.cleanup)
        self.dir = Path(self.tmp.name)

    def write(self, boxes):
        return read_box_file(write_boxes(self.dir / "t.box", boxes))

    def test_matches_scummc_reference_file(self):
        # road.box ships with ScummC's sources and was saved by ScummC's own
        # box editor: rebuilding it from its boxes must give the same data.
        refs = glob.glob(str(ROOT / "build/src/scummc-*/examples/road/road.box"))
        if not refs:
            self.skipTest("ScummC sources not unpacked (run tools/bootstrap)")
        ref = read_box_file(refs[0])
        boxes = [Box(points, name, mask, flags, scale) for name, points, mask, flags, scale in ref.boxes]
        slots = [struct.unpack_from("<4H", ref.scal, 8 + 8 * i) for i in range(4)]
        ours = read_box_file(write_boxes(self.dir / "road.box", boxes, scale_slots=slots))
        self.assertEqual(ours.boxd, ref.boxd)
        self.assertEqual(len(ours.matrix), len(ref.matrix))
        # Row 0 is the engine's dummy box, which nothing routes through. The
        # editor's run-length encoder compares against row 0 instead of the
        # current row, so it writes one wrong entry there; skip that row.
        self.assertEqual(ours.matrix[1:], ref.matrix[1:])
        self.assertEqual(ours.scal, ref.scal)

    def test_rects_sharing_an_edge_connect(self):
        m = box_matrix([Box.rect(0, 100, 50, 150), Box.rect(50, 120, 100, 140)])
        self.assertEqual(m[1][2], 2)
        self.assertEqual(m[2][1], 1)

    def test_separate_rects_do_not_connect(self):
        m = box_matrix([Box.rect(0, 100, 50, 150), Box.rect(60, 100, 100, 150)])
        self.assertEqual(m[1][2], 255)

    def test_route_goes_through_the_middle_box(self):
        m = box_matrix([Box.rect(0, 0, 10, 10), Box.rect(10, 0, 20, 10), Box.rect(20, 0, 30, 10)])
        self.assertEqual(m[1][3], 2)
        self.assertEqual(m[3][1], 2)

    def test_invisible_boxes_do_not_connect(self):
        m = box_matrix([Box.rect(0, 0, 10, 10), Box.rect(10, 0, 20, 10, flags=0x80)])
        self.assertEqual(m[1][2], 255)

    def test_corners_are_stored_clockwise_from_the_top_left(self):
        expected = [(0, 0), (50, 0), (50, 20), (0, 20)]
        for given in ([(50, 20), (50, 0), (0, 0), (0, 20)],   # counter-clockwise
                      [(50, 20), (0, 20), (0, 0), (50, 0)]):  # clockwise, other start
            with self.subTest(given=given):
                f = self.write([Box(given, name="b")])
                self.assertEqual(f.boxes[0][1], expected)
                self.assertEqual(f.boxes[0][0], "b")

    def test_box_needs_four_points(self):
        with self.assertRaises(ValueError):
            write_boxes(self.dir / "bad.box", [Box([(0, 0), (1, 0), (1, 1)])])


if __name__ == "__main__":
    unittest.main()
