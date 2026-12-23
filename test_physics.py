"""Check the equations in MODEL.md independently of the learning pipeline.

Run from the project directory with python -m unittest -v test_physics.
"""

import math
import unittest

import numpy as np
from scipy.optimize import minimize_scalar

import physics as model


def reference_cost(p, v, rate, world):
    """Start from the manuscript's drag force, power and duration equations."""
    r, r0 = rate / 60, p["R0"] / 60
    length = v / r
    shift = 0 if world == "paper" else 0.13 * math.tanh((v - 1.24) / 0.21)
    penalty = p["a"] * math.log(r / (r0 * math.exp(shift))) ** 2
    penalty += p["b"] * math.log(length / p["L0"]) ** 2
    efficiency = p["eta"] / math.exp(penalty)
    drag = p["K"] * v * v
    power = p["P0"] + drag * v / efficiency
    return power * (1 / v)  # Joules for one metre


class PhysicsTests(unittest.TestCase):
    def test_units_and_vectorized_cost(self):
        for p in model.PROFILES.values():
            v0 = p["R0"] / 60 * p["L0"]
            expected_power = p["P0"] + p["K"] * v0**3 / p["eta"]
            self.assertAlmostEqual(v0 * model.cost(p, v0, p["R0"]), expected_power)
            for world in model.WORLDS:
                v = np.array([1.0, 1.24, 1.4, 1.8])
                rates = np.array([model.limits(p, speed)[0] for speed in v])
                expected = [reference_cost(p, s, r, world) for s, r in zip(v, rates)]
                np.testing.assert_allclose(model.cost(p, v, rates, world), expected,
                                           rtol=1e-12)

    def test_constant_efficiency_table_2(self):
        # Setting the two penalties to zero is only a check of cost().
        # A unique cadence optimum does not exist under constant efficiency.
        ratios = [0.50, 0.75, 1.00, 1.25, 1.50]
        for profile in model.PROFILES.values():
            p = dict(profile, a=0, b=0)
            ve = (p["P0"] * p["eta"] / (2 * p["K"])) ** (1 / 3)
            base = model.cost(p, ve, p["R0"])
            self.assertEqual(base, model.cost(p, ve, p["R0"] + 2))
            values = [model.cost(p, ve * u, p["R0"]) / base for u in ratios]
            np.testing.assert_allclose(values, [(2 / u + u*u) / 3 for u in ratios],
                                       rtol=1e-12)
            self.assertEqual([round(float(x), 4) for x in values],
                             [1.4167, 1.0764, 1.0000, 1.0542, 1.1944])

    def test_eq_10_and_shift(self):
        for p in model.PROFILES.values():
            v0 = p["R0"] * p["L0"] / 60
            wa = p["a"] / (p["a"] + p["b"])
            wb = 1 - wa
            for v in [0.80, 1.24, v0, 1.80]:
                rate = model.unconstrained(p, v)
                self.assertAlmostEqual(rate, p["R0"] * (v/v0)**wb)
                self.assertAlmostEqual(60*v/rate, p["L0"] * (v/v0)**wa)
                delta = 0.13 * math.tanh((v - 1.24) / 0.21)
                shifted = model.unconstrained(p, v, "shift")
                self.assertAlmostEqual(shifted / rate, math.exp(wa * delta))
                # The two surfaces coincide at the zero crossing.
                if v == 1.24:
                    self.assertAlmostEqual(model.cost(p, v, rate, "shift"),
                                           model.cost(p, v, rate, "paper"))

    def test_constrained_optimum_against_numerical_search(self):
        cases = set()
        for key, p in model.PROFILES.items():
            for world in model.WORLDS:
                for v in [0.60, 0.80, *model.SPEEDS, 1.85, 2.17]:
                    with self.subTest(profile=key, world=world, speed=v):
                        lo = max(p["Rmin"], 60*v/p["Lmax"])
                        hi = min(p["Rmax"], 60*v/p["Lmin"])
                        self.assertEqual(model.limits(p, v), (lo, hi))
                        best = model.optimum(p, v, world)
                        self.assertTrue(lo <= best <= hi)
                        cases.add("lower" if best == lo else "upper" if best == hi
                                  else "interior")
                        def objective(r):
                            return reference_cost(p, v, r, world)
                        # An open-interval search can miss either endpoint.
                        fit = minimize_scalar(objective, method="bounded",
                                              bounds=(lo, hi), options={"xatol": 1e-10})
                        self.assertTrue(fit.success)
                        numeric = min([lo, fit.x, hi], key=objective)
                        self.assertAlmostEqual(best, numeric, delta=5e-6)
                        self.assertAlmostEqual(model.cost(p, v, best, world),
                                               objective(numeric), delta=1e-8)
        self.assertEqual(cases, {"lower", "upper", "interior"})

    def test_cost_band_including_clipped_optima(self):
        for p in model.PROFILES.values():
            for world in model.WORLDS:
                for v in [0.60, 1.00, 1.24, 1.40, 1.80]:
                    lo, hi = model.limits(p, v)
                    best = model.optimum(p, v, world)
                    self.assertEqual(model.band(p, v, world, 0), (best, best))
                    for tol in [1e-9, 0.01, 1.0]:
                        lower, upper = model.band(p, v, world, tol)
                        self.assertTrue(lo <= lower <= best <= upper <= hi)
                        ceiling = (1 + tol) * reference_cost(p, v, best, world)
                        for r, bound in ((lower, lo), (upper, hi)):
                            value = reference_cost(p, v, r, world)
                            self.assertLessEqual(value, ceiling + 1e-8)
                            if r != bound:
                                self.assertAlmostEqual(value, ceiling, delta=1e-8)

    def test_frontier_against_pairwise_dominance(self):
        speeds = np.arange(80, 186)/100
        for p in model.PROFILES.values():
            for world in model.WORLDS:
                rows = model.frontier(p, world, list(reversed(speeds)))
                self.assertEqual([r["speed"] for r in rows], list(speeds))
                self.assertEqual({r["pareto"] for r in rows}, {True, False})
                for r in rows:
                    self.assertAlmostEqual(r["rate"] * r["length"] / 60, r["speed"])
                    self.assertAlmostEqual(r["cost"], reference_cost(
                        p, r["speed"], r["rate"], world))
                    dominated = any(q["speed"] > r["speed"] and q["cost"] <= r["cost"]
                                    for q in rows)
                    self.assertEqual(r["pareto"], not dominated)

    def test_extreme_feasible_speeds(self):
        # Rmin * Lmin / 60 can come back a few ulps below Rmin after division.
        for p in model.PROFILES.values():
            for key, sign in [("min", -1), ("max", 1)]:
                rate = p["R" + key]
                v = rate * p["L" + key] / 60
                lo, hi = model.limits(p, v)
                self.assertLessEqual(lo, hi)
                self.assertAlmostEqual(lo, rate)
                self.assertAlmostEqual(hi, rate)
                for world in model.WORLDS:
                    self.assertAlmostEqual(model.optimum(p, v, world), rate)
                with self.assertRaises(ValueError):
                    model.optimum(p, v + sign * 1e-6)

    def test_invalid_inputs(self):
        p = model.PROFILES["A"]
        for value in [0, -1, math.nan, math.inf, -math.inf]:
            for fn, args in [(model.limits, (p, value)),
                             (model.cost, (p, value, 35)),
                             (model.cost, (p, 1, value)),
                             (model.unconstrained, (p, value))]:
                with self.subTest(function=fn.__name__, value=value):
                    with self.assertRaises(ValueError):
                        fn(*args)
        for tol in [-1, math.nan, math.inf]:
            with self.assertRaises(ValueError):
                model.band(p, 1.4, tolerance=tol)
        with self.assertRaises(ValueError):
            model.optimum(p, 1.4, "unknown")


if __name__ == "__main__":
    unittest.main()
