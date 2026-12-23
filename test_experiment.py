"""Independent checks on the saved simulation. Run python -m unittest -v."""

import json
import unittest

import experiment as ex
import numpy as np
import pandas as pd

from physics import PROFILES, SPEEDS, WORLDS, band, cost, limits, optimum


class ExperimentTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.trials = pd.read_csv(ex.OUT / "trials.csv")
        cls.samples = pd.read_csv(ex.OUT / "samples.csv")
        cls.app = json.loads((ex.OUT / "experiment.json").read_text(encoding="utf-8"))

    def test_design_and_coverage(self):
        self.assertEqual(set(self.samples.speed) & set(self.trials.speed), set())
        self.assertEqual(sorted(self.samples.speed.unique()), [i/100 for i in range(95, 186, 10)])
        self.assertEqual(sorted(self.trials.speed.unique()), [i/10 for i in range(10, 19)])
        self.assertEqual(len(self.samples), 3 * 2 * 3 * 110)
        self.assertEqual(len(self.trials), 3 * 2 * 3 * 9 * 30 * 3)
        self.assertEqual(len(self.app["demos"]), 3 * 2 * 3 * 9)
        dimensions = ["profile", "world", "noise", "speed", "repeat", "model"]
        self.assertFalse(self.trials.duplicated(dimensions).any())
        for col, levels in zip(dimensions, [PROFILES, WORLDS, [0, 3, 8], SPEEDS,
                                             range(1, 31), ["theory", "poly", "forest"]]):
            self.assertEqual(set(self.trials[col]), set(levels))
        for (profile, world, _, v), d in self.samples.groupby(dimensions[:4]):
            p = PROFILES[profile]
            np.testing.assert_allclose(d.rate, np.linspace(*limits(p, v), 11))
            np.testing.assert_allclose(d.rate * d.length, v * 60)
            np.testing.assert_allclose(d.truth, cost(p, v, d.rate, world))

    def test_noise_model_and_pairing(self):
        for _, sample in self.samples.groupby("profile"):
            factors = []
            for (_, noise), d in sample.groupby(["world", "noise"]):
                mult = (d.observed / d.truth).to_numpy()
                if noise == 0:
                    np.testing.assert_allclose(mult, 1)
                    continue
                # Undo the lognormal transform. The underlying draws should
                # match within a profile across all four noisy conditions.
                sigma = np.sqrt(np.log(1 + (noise / 100)**2))
                factors.append((np.log(mult) + sigma**2/2) / sigma)
            for z in factors[1:]:
                np.testing.assert_allclose(z, factors[0], atol=1e-11)
        draws = np.random.default_rng(371).standard_normal(250_000)
        for level in [3, 8]:
            y = ex.noise_factor(draws, level)
            self.assertAlmostEqual(y.mean(), 1, delta=0.001)
            self.assertAlmostEqual(y.std() / y.mean(), level / 100, delta=0.001)

    def test_plateau_policy(self):
        rates = np.arange(1, 8)
        self.assertEqual(ex.pick_rate(rates, [3, 2, 2, 2, 3, 4, 5]), 3)
        self.assertEqual(ex.pick_rate(rates, [3, 2, 2, 2, 2, 4, 5]), 3)
        self.assertEqual(ex.pick_rate(rates, [2, 2, 9, 9, 9, 2, 2]), 2)

    def test_all_decisions_against_physics(self):
        for (profile, world, v), table in self.trials.groupby(["profile", "world", "speed"]):
            p = PROFILES[profile]
            lo, hi = limits(p, v)
            rates = np.linspace(lo, hi, 61)
            best = optimum(p, v, world)
            minimum = cost(p, v, best, world)
            lower, upper = band(p, v, world)
            achieved = cost(p, v, table.rate, world)
            np.testing.assert_allclose(table.best, best)
            np.testing.assert_allclose(table.minimum, minimum)
            np.testing.assert_allclose(table.cost, achieved)
            np.testing.assert_allclose(table.rate_error, abs(table.rate - best), atol=1e-9)
            np.testing.assert_allclose(table.loss, (achieved - minimum) / minimum * 100, atol=1e-9)
            np.testing.assert_array_equal(table.hit, table.rate.between(lower - 1e-10, upper + 1e-10))
            self.assertTrue(table.rate.between(lo - 1e-10, hi + 1e-10).all())
            np.testing.assert_allclose(table.grid_loss,
                                       100 * (cost(p, v, rates, world).min()/minimum - 1),
                                       atol=1e-9)
            learners = table[table.model != "theory"]
            self.assertTrue((learners.loss + 1e-10 >= learners.grid_loss).all())
            indices = (learners.rate - lo) / (hi - lo) * 60
            np.testing.assert_allclose(indices, indices.round(), atol=1e-9)
            np.testing.assert_allclose(table.rate[table.model == "theory"], optimum(p, v))
        exact = self.trials.query("world == 'paper' and model == 'theory'")
        self.assertTrue((exact[["loss", "mae", "rmse", "rate_error"]] == 0).all().all())
        self.assertTrue((self.trials.rmse + 1e-10 >= self.trials.mae).all())

    def test_snapshot_curves_and_errors(self):
        first = self.trials[self.trials.repeat == 1].set_index(
            ["profile", "world", "noise", "speed", "model"]).sort_index()
        checked = set()
        for demo in self.app["demos"]:
            key = (demo["profile"], demo["world"], demo["noise"], demo["speed"])
            self.assertNotIn(key, checked)
            checked.add(key)
            p, v = PROFILES[key[0]], key[3]
            rates = np.linspace(*limits(p, v), 61)
            true = cost(p, v, rates, key[1])
            np.testing.assert_allclose(demo["rates"], rates)
            np.testing.assert_allclose(demo["truth"], true)
            np.testing.assert_allclose(demo["theory"], cost(p, v, rates))
            np.testing.assert_allclose([demo["low"], demo["high"]], band(p, v, key[1]))
            for model in ("poly", "forest", "theory"):
                row = first.loc[key + (model,)]
                err = np.array(demo[model]) - true
                self.assertAlmostEqual(abs(err).mean(), row.mae)
                self.assertAlmostEqual(np.sqrt((err**2).mean()), row.rmse)
                self.assertAlmostEqual(demo["base" if model == "theory" else model+"_rate"], row.rate)
                if model != "theory":
                    index = np.argmin(abs(rates - row.rate))
                    self.assertAlmostEqual(demo[model][index], min(demo[model]))

    def test_saved_summary_and_pooled(self):
        for name, keys, n in [("summary", ["profile", "world", "noise", "speed", "model"], 30),
                              ("pooled", ["world", "noise", "model"], 810)]:
            csv = pd.read_csv(ex.OUT / (name + ".csv"))
            pd.testing.assert_frame_equal(csv, pd.DataFrame(self.app[name]), check_dtype=False,
                                          check_exact=False, rtol=1e-9, atol=1e-9)
            groups = self.trials.groupby(keys)
            self.assertEqual(len(csv), groups.ngroups)
            expected = groups[["mae", "rmse", "loss", "rate_error", "hit"]].mean()
            expected["hit"] *= 100
            expected["p90"] = groups.loss.quantile(0.9)
            expected["n"] = n
            pd.testing.assert_frame_equal(csv.set_index(keys).sort_index()[expected.columns],
                                          expected, check_dtype=False, atol=1e-9)

    def test_replay_noisy_and_clean(self):
        """Replay one profile in two worlds and compare both noise realizations."""
        with ex.threadpool_limits(limits=1):
            for world in WORLDS:
                rows, _, _ = ex.run_case("B", world, repeats=2)
                saved = self.trials.query("profile == 'B' and world == @world and repeat <= 2")
                pd.testing.assert_frame_equal(pd.DataFrame(rows), saved.reset_index(drop=True),
                                              check_dtype=False, check_exact=False, atol=1e-9)


if __name__ == "__main__":
    unittest.main()
