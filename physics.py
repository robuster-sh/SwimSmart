"""SwimSmart. A controlled example based on the supplied manuscript, equations 1–10.

R is in complete cycles per minute. The manuscript uses r = R / 60.
These parameters illustrate the mathematics and have no fitted physiological meaning.
"""
import math

import numpy as np

PROFILES = {
    # Baseline power (W), drag coefficient (kg/m), peak efficiency, reference
    # cadence and stroke length, penalties, then simple feasibility bounds.
    "A": dict(P0=155, K=23, eta=0.23, R0=38, L0=2.1, a=2.6, b=2.6,
              Rmin=24, Rmax=58, Lmin=1.35, Lmax=2.40),
    "B": dict(P0=185, K=26, eta=0.20, R0=44, L0=1.8, a=4.0, b=1.5,
              Rmin=28, Rmax=65, Lmin=1.25, Lmax=2.10),
    "C": dict(P0=135, K=19, eta=0.24, R0=34, L0=2.35, a=1.4, b=4.5,
              Rmin=21, Rmax=53, Lmin=1.45, Lmax=2.65),
}
WORLDS = ("paper", "shift")
SPEEDS = np.round(np.arange(1.0, 1.81, 0.1), 2)


def limits(p, v):
    """At speed v, L = 60v/R. Intersect cadence and length constraints."""
    if not math.isfinite(v) or v <= 0:
        raise ValueError("Speed must be positive and finite")
    lo = max(p["Rmin"], 60*v/p["Lmax"])
    hi = min(p["Rmax"], 60*v/p["Lmin"])
    if lo > hi and math.isclose(lo, hi, rel_tol=1e-14):
        lo = hi = p["Rmin"] if hi < p["Rmin"] else p["Rmax"]
    if not (0 < lo <= hi):
        raise ValueError("No feasible cycle at this speed")
    return float(lo), float(hi)


def offset(v, world):
    """A deliberate departure from the paper for the stress test."""
    if world == "paper":
        return 0.0
    if world == "shift":
        return 0.13*np.tanh((np.asarray(v)-1.24)/0.21)
    raise ValueError("Unknown simulation world")


def cost(p, v, R, world="paper"):
    """Cycle-averaged gross energy per metre. No starts, turns or fatigue."""
    v, R = np.asarray(v), np.asarray(R)
    if not (np.isfinite(v).all() and np.isfinite(R).all()) or np.any(v <= 0) or np.any(R <= 0):
        raise ValueError("Speed and cadence must be positive")
    L = 60*v/R
    x = np.log(R/p["R0"])
    y = np.log(L/p["L0"])
    effective = p["eta"]*np.exp(-p["a"]*(x-offset(v, world))**2-p["b"]*y**2)
    return p["P0"]/v + p["K"]*v**2/effective


def unconstrained(p, v, world="paper"):
    """Minimize a(x-delta)^2 + b(s-x)^2 in x, then undo the logarithm."""
    if not math.isfinite(v) or v <= 0:
        raise ValueError("Speed must be positive and finite")
    s = math.log(60*v/(p["R0"]*p["L0"]))
    x = (p["a"]*offset(v, world) + p["b"]*s)/(p["a"]+p["b"])
    return p["R0"]*math.exp(x)


def optimum(p, v, world="paper"):
    lo, hi = limits(p, v)
    return min(hi, max(lo, unconstrained(p, v, world)))


def band(p, v, world="paper", tolerance=0.01):
    """Feasible rates with C <= (1 + tolerance) times the feasible minimum.

    Subtract P0/v first. The remaining term equals its unconstrained
    minimum times exp((a+b) * log(R/R_free)^2). This also handles clipping.
    """
    if not math.isfinite(tolerance) or tolerance < 0:
        raise ValueError("Tolerance must be finite and nonnegative")
    lo, hi = limits(p, v)
    best = optimum(p, v, world)
    if tolerance == 0 or lo == hi:
        return best, best
    free = unconstrained(p, v, world)
    baseline = p["P0"]/v
    ceiling = (1+tolerance)*cost(p, v, best, world)
    ratio = (ceiling-baseline)/(cost(p, v, free, world)-baseline)
    radius = math.sqrt(max(0, math.log(ratio))/(p["a"]+p["b"]))
    return max(lo, min(best, free*math.exp(-radius))), min(hi, max(best, free*math.exp(radius)))


def frontier(p, world, speeds):
    """Keep all nondominated analytic minima on the supplied speed grid."""
    rows, lowest = [], math.inf
    for v in sorted(set(speeds), reverse=True):
        R = optimum(p, v, world)
        C = float(cost(p, v, R, world))
        rows.append(dict(speed=float(v), rate=R, length=60*v/R, cost=C, pareto=C<lowest))
        lowest = min(lowest, C)
    return rows[::-1]
