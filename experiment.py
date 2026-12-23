"""SwimSmart | Fit two regressors and score their decisions in virtual worlds.

Run python experiment.py. No human measurements are used. All model fits are
per profile and per world. Costs are in J/m and cadences in cycles/minute.
"""

import os
for key in ("OMP_NUM_THREADS", "OPENBLAS_NUM_THREADS", "MKL_NUM_THREADS"):
    os.environ[key] = "1"

import json
from pathlib import Path

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import LinearRegression
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import PolynomialFeatures, StandardScaler
from threadpoolctl import threadpool_limits

from physics import PROFILES, SPEEDS, WORLDS, band, cost, limits, optimum

OUT = Path(__file__).resolve().parent / "results"
TRAIN_SPEEDS = np.round(np.arange(0.95, 1.86, 0.1), 2)
LEVELS = (0, 3, 8)
REPEATS = 30
SEED = 42


def design(p, speeds, n_rates):
    """Build rows [speed, cadence] with evenly spaced feasible cadences."""
    return np.array([[v, r] for v in speeds
                     for r in np.linspace(*limits(p, v), n_rates)])


def noise_factor(z, level):
    """Lognormal multiplier with mean 1 and coefficient of variation level/100."""
    variance = np.log1p((level / 100)**2)
    return np.exp(np.sqrt(variance) * z - variance / 2)


def fit_predict(train_x, observed, test_x):
    """Learn cost using only speed and cadence. Score on unseen speeds later."""
    # Expanding two standardized inputs gives powers and interactions up to
    # degree three. LinearRegression supplies its own constant term.
    poly = make_pipeline(StandardScaler(), PolynomialFeatures(3, include_bias=False),
                         LinearRegression())
    forest = RandomForestRegressor(n_estimators=100, random_state=SEED, n_jobs=1)
    return {key: model.fit(train_x, observed).predict(test_x)
            for key, model in (("poly", poly), ("forest", forest))}


def pick_rate(rates, predicted):
    """Take the middle minimizing candidate, using the lower one for even ties.

    Forests can give whole plateaus. This avoids always taking the first
    edge. Even for separate minima we return an actual minimizing point.
    """
    ties = np.flatnonzero(np.isclose(predicted, np.min(predicted), rtol=1e-12, atol=0))
    return rates[ties[(len(ties) - 1) // 2]]


def reference(p, v, rates, world):
    """The simulated truth is for evaluation. The prior always uses the paper."""
    best = optimum(p, v, world)
    low, high = band(p, v, world)
    return dict(rates=rates, truth=cost(p, v, rates, world), theory=cost(p, v, rates),
                best=best, base=optimum(p, v), minimum=cost(p, v, best, world),
                low=low, high=high)


def evaluate(p, v, world, ref, curves):
    """Measure cost accuracy and the true cost of following each recommendation."""
    grid_loss = max(0.0, 100 * (ref["truth"].min() / ref["minimum"] - 1))
    for model, predicted in curves.items():
        error = predicted - ref["truth"]
        # Theory has an exact continuous solution. Learned curves get 61
        # choices. The best possible grid loss quantifies this asymmetry.
        rate = ref["base"] if model == "theory" else pick_rate(ref["rates"], predicted)
        achieved = cost(p, v, rate, world)
        loss = max(0.0, 100 * (achieved / ref["minimum"] - 1))
        yield dict(model=model, mae=np.mean(abs(error)), rmse=np.sqrt(np.mean(error**2)),
                   rate=rate, best=ref["best"], rate_error=abs(rate - ref["best"]),
                   cost=achieved, minimum=ref["minimum"], loss=loss, grid_loss=grid_loss,
                   hit=int(loss <= 1 + 1e-10))


def run_case(profile, world, repeats=REPEATS):
    """Reuse the same draws across noise levels and worlds for paired comparisons."""
    p = PROFILES[profile]
    train_x = design(p, TRAIN_SPEEDS, 11)
    test_x = design(p, SPEEDS, 61)
    exact = cost(p, *train_x.T, world)
    rng = np.random.default_rng([SEED, ord(profile)])
    draws = rng.standard_normal((repeats, len(train_x)))
    blocks = test_x.reshape(len(SPEEDS), 61, 2)
    refs = [reference(p, v, block[:, 1], world) for v, block in zip(SPEEDS, blocks)]

    trials, demos, samples = [], [], []
    for noise in LEVELS:
        context = dict(profile=profile, world=world, noise=noise)
        for repeat, z in enumerate(draws, start=1):
            observed = exact * noise_factor(z, noise)
            # Identical data and fixed seeds give identical fits at zero noise.
            if repeat == 1 or noise > 0:
                estimates = fit_predict(train_x, observed, test_x)
                if any(not np.isfinite(y).all() or y.min() <= 0 for y in estimates.values()):
                    raise ValueError("Invalid model cost on the evaluation grid")
            if repeat == 1:
                for (v, rate), actual, measured in zip(train_x, exact, observed):
                    samples.append(dict(**context, repeat=repeat, speed=v, rate=rate,
                                        length=60*v/rate, truth=actual, observed=measured))
            for i, (v, ref) in enumerate(zip(SPEEDS, refs)):
                batch = slice(61*i, 61*(i+1))
                curves = {"theory": ref["theory"], "poly": estimates["poly"][batch],
                          "forest": estimates["forest"][batch]}
                rows = list(evaluate(p, v, world, ref, curves))
                trials.extend(dict(**context, speed=v, repeat=repeat, **row) for row in rows)
                if repeat == 1:
                    selected = {r["model"]: r["rate"] for r in rows}
                    demos.append(dict(**context, speed=v, **ref, poly=curves["poly"],
                                      forest=curves["forest"], poly_rate=selected["poly"],
                                      forest_rate=selected["forest"]))
    return trials, demos, samples


def summarize(trials, keys):
    """Equal weight per trial and speed. RMSE averages the per-curve RMSEs."""
    summary = trials.groupby(keys, sort=False, as_index=False).agg(
        n=("loss", "size"), mae=("mae", "mean"), rmse=("rmse", "mean"),
        loss=("loss", "mean"), p90=("loss", lambda x: x.quantile(0.9)),
        hit=("hit", "mean"), rate_error=("rate_error", "mean"))
    summary["hit"] *= 100
    return summary


def build():
    trials, demos, samples = [], [], []
    for profile in PROFILES:
        for world in WORLDS:
            print("Simulating", profile, world, flush=True)
            rows, display, training = run_case(profile, world)
            trials.extend(rows)
            demos.extend(display)
            samples.extend(training)
    trials = pd.DataFrame(trials)
    summary = summarize(trials, ["profile", "world", "noise", "speed", "model"])
    pooled = summarize(trials, ["world", "noise", "model"])
    return dict(demos=pd.DataFrame(demos), summary=summary, pooled=pooled,
                trials=trials, samples=pd.DataFrame(samples))


def save(tables, output=OUT):
    """CSV keeps the full precision. The app uses a compact copy of the results."""
    output.mkdir(exist_ok=True, parents=True)
    for key in ("summary", "pooled", "trials", "samples"):
        tables[key].to_csv(output / f"{key}.csv", index=False, lineterminator="\n")
    snapshot = {key: json.loads(tables[key].to_json(orient="records", double_precision=10))
                for key in ("demos", "summary", "pooled")}
    (output / "experiment.json").write_text(
        json.dumps(snapshot, separators=(",", ":"), allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    with threadpool_limits(limits=1):
        tables = build()
        save(tables)
    print(tables["pooled"].round(4).to_string(index=False))
