"""Independent cross-check against PyJHora (the library the sibling MCP servers use).

PyJHora's default panchanga is approximate (its sunrise is ~4 minutes later than Drik's and its tithi end times are
within ~8 minutes), so tolerances are loose. The point is to catch gross errors: wrong tithi, wrong day, wrong month.
"""

import random
import unittest
from datetime import date, timedelta

from common import *  # noqa: F401,F403
import elements

try:
    from jhora.panchanga import drik
    from jhora import utils
    HAVE = True
except Exception:  # pragma: no cover
    HAVE = False


@unittest.skipUnless(HAVE, "PyJHora not installed")
class TestAgainstPyJHora(PanchangTestCase):
    place = None

    @classmethod
    def setUpClass(cls):
        cls.place = drik.Place("Mumbai", MUMBAI.latitude, MUMBAI.longitude, 5.5)

    def pj(self, d):
        jd = utils.julian_day_number(drik.Date(d.year, d.month, d.day), (0, 0, 0))
        return drik.tithi(jd, self.place, force_tithi_at_sunrise=True), drik.sunrise(jd, self.place)

    def test_tithi_at_sunrise_and_end(self):
        rng = random.Random(3)
        checked = 0
        for _ in range(40):
            d = date(2022, 1, 1) + timedelta(days=rng.randrange(0, 1800))
            t, sr = self.pj(d)
            f = astro.day_frame(d, MUMBAI, OPT)
            idx, s, e = elements.span(E, "tithi", f.sunrise)
            # skip days where sunrise is within 20 minutes of a boundary (the two sunrise definitions may disagree)
            if min(f.sunrise - s, e - f.sunrise) * 1440 < 20:
                continue
            self.assertEqual(idx + 1, t[0], d)
            end_h = astro.jd_to_dt(e, MUMBAI.tz)
            hours = end_h.hour + end_h.minute / 60 + (end_h.date() - d).days * 24
            self.assertLess(abs(hours - t[2]) * 60, 30.0, (d, hours, t[2]))  # PyJHora is the looser instrument
            checked += 1
        self.assertGreater(checked, 30)

    def test_sunrise_close(self):
        for k in range(0, 360, 30):
            d = date(2026, 1, 1) + timedelta(days=k)
            _, sr = self.pj(d)
            f = astro.day_frame(d, MUMBAI, OPT)
            mine = astro.jd_to_dt(f.sunrise, MUMBAI.tz)
            self.assertLess(abs(mine.hour + mine.minute / 60 + mine.second / 3600 - sr[0]) * 60, 8.0, d)


if __name__ == "__main__":
    unittest.main(verbosity=2)
