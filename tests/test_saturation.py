"""Offline tests. Run:  python -m unittest discover -s tests   (changes nothing on screen)"""
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import saturation as s  # noqa: E402


def cell(m, i, j):
    return m[i * 5 + j]


class Matrix(unittest.TestCase):
    def test_normal_is_identity(self):
        m = s.saturation_matrix(1.0)
        for i in range(5):
            for j in range(5):
                self.assertAlmostEqual(cell(m, i, j), 1.0 if i == j else 0.0)

    def test_zero_is_grey(self):
        m = s.saturation_matrix(0.0)
        for j in range(3):   # every output channel gets the same luminance mix
            self.assertAlmostEqual(cell(m, 0, j), s.LR)
            self.assertAlmostEqual(cell(m, 1, j), s.LG)
            self.assertAlmostEqual(cell(m, 2, j), s.LB)

    def test_white_and_greys_stay_unchanged(self):
        for sat in (0.0, 0.5, 1.75, 3.0):
            m = s.saturation_matrix(sat)
            for j in range(3):   # white (1,1,1) in -> column sums must be 1
                self.assertAlmostEqual(sum(cell(m, i, j) for i in range(3)), 1.0)

    def test_more_saturation_pushes_red_further(self):
        red = lambda m: sum([1, 0, 0][i] * cell(m, i, 0) for i in range(3))
        self.assertGreater(red(s.saturation_matrix(2.0)), red(s.saturation_matrix(1.0)))


class Settings(unittest.TestCase):
    def test_round_trip_and_clamp(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "sub" / "settings.json"
            self.assertEqual(s.load_value(p), 100)          # missing file -> normal
            s.save_value(175, p)
            self.assertEqual(s.load_value(p), 175)
            s.save_value(9999, p)
            self.assertEqual(s.load_value(p), 300)          # clamped to the slider range
            p.write_text("not json", encoding="utf-8")
            self.assertEqual(s.load_value(p), 100)
            p.write_text(json.dumps({"saturation": "abc"}), encoding="utf-8")
            self.assertEqual(s.load_value(p), 100)
            p.write_text("[1, 2]", encoding="utf-8")
            self.assertEqual(s.load_value(p), 100)

    def test_settings_live_in_appdata(self):
        self.assertIn("Saturation", str(s.settings_path()))
        self.assertNotIn(str(Path(s.__file__).parent), str(s.settings_path()))


if __name__ == "__main__":
    unittest.main()
