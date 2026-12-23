"""Checks on the data used by the interactive front end."""
import json
import unittest
import re

import numpy as np
import pandas as pd

from build import ROOT, OUT
from physics import PROFILES, limits, cost, optimum


class OutputTests(unittest.TestCase):
    def test_published_data(self):
        text = (ROOT/"index.html").read_text(encoding="utf-8")
        raw = re.search(r'id="snapshot">(.+?)</script>', text).group(1)
        snapshot = json.loads(raw)
        self.assertEqual(snapshot["profiles"], PROFILES)
        batch = json.loads((OUT/"experiment.json").read_text(encoding="utf-8"))
        for key in ("demos", "summary"):
            self.assertEqual(batch[key], snapshot[key])
        for key in ("resolution", "frontier"):
            pd.testing.assert_frame_equal(pd.DataFrame(snapshot[key]), pd.read_csv(OUT/f"{key}.csv"),
                                          check_exact=False, rtol=1e-8, atol=1e-8)

    def test_chart_repeats(self):
        """Check ordering, values, and means of every group of bars on the noise tab."""
        html = (ROOT/"index.html").read_text(encoding="utf-8")
        data = json.loads(re.search(r'id="snapshot">(.+?)</script>', html).group(1))
        trials = pd.read_csv(OUT/"trials.csv")
        lookup = trials.set_index(["profile", "world", "noise", "speed", "model", "repeat"]).loss
        self.assertEqual(len(data["runs"]), 162)
        for row in data["summary"]:
            fields = tuple(row[k] for k in ("profile", "world", "noise", "speed", "model"))
            key = "|".join(map(str, fields[:3])) + f"|{fields[3]:.1f}"
            values = data["runs"][key][row["model"]]
            self.assertEqual(len(values), 30)
            np.testing.assert_allclose(values, [lookup[fields + (i,)] for i in range(1, 31)],
                                       rtol=1e-8, atol=1e-12)
            self.assertAlmostEqual(np.mean(values), row["loss"])

    def test_grid_resolution(self):
        data = pd.read_csv(OUT/"resolution.csv")
        self.assertEqual(len(data), 270)
        for fields, rows in data.groupby(["profile", "world", "speed"]):
            code, world, v = fields
            p = PROFILES[code]
            exact = cost(p, v, optimum(p, v, world), world)
            self.assertEqual(rows.n.tolist(), [11, 31, 61, 121, 241])
            self.assertTrue(np.all(np.diff(rows.loss) <= 1e-9))
            for r in rows.itertuples():
                grid = np.linspace(*limits(p, v), r.n)
                expected = 100*(min(cost(p, v, grid, world))/exact-1)
                self.assertAlmostEqual(r.loss, expected)
        self.assertLess(data[data.n == 61].loss.max(), 0.0084)

    def test_published_examples(self):
        f = pd.read_csv(OUT/"frontier.csv")
        b = f[(f.profile == "B") & (f.world == "shift")]
        self.assertEqual(len(b), 106)
        self.assertAlmostEqual(b.loc[b.cost.idxmin(), "speed"], .95)
        fast = b[b.speed >= 1.5]
        self.assertAlmostEqual(fast.cost.min()/10, 41.59, places=2)
        summary = pd.read_csv(OUT/"pooled.csv")
        shift = summary[(summary.world=="shift") & (summary.noise==3)].set_index("model")
        for k, loss in {"theory":.745, "poly":.200, "forest":1.178}.items():
            self.assertAlmostEqual(shift.loc[k,"loss"], loss, places=3)


if __name__ == "__main__":
    unittest.main()
