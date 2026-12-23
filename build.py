"""Run the simulation, build the pace frontier and bundle a single offline page."""
from pathlib import Path
import csv
import json
import sys
import subprocess

import numpy as np
from physics import PROFILES, WORLDS, SPEEDS, cost, frontier, limits, optimum

ROOT = Path(__file__).resolve().parent
OUT = ROOT/"results"
WEB = ROOT/"web"
OUT.mkdir(exist_ok=True)


def save_table(filename, records):
    with (OUT / filename).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(records[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(records)


def grids():
    """Separate the model's error from the cost of a discretized search."""
    sensitivity, boundaries = [], []
    for code, p in PROFILES.items():
        for world in WORLDS:
            rows = frontier(p, world, np.arange(80, 186)/100)
            boundaries.extend(dict(profile=code, world=world, **row) for row in rows)
            for v in SPEEDS:
                best = optimum(p, v, world)
                minimum = cost(p, v, best, world)
                for n in (11, 31, 61, 121, 241):
                    grid = np.linspace(*limits(p, v), n)
                    energy = cost(p, v, grid, world)
                    sensitivity.append(dict(profile=code, world=world, speed=v, n=n,
                                            grid_rate=grid[energy.argmin()], best=best,
                                            loss=max(0, 100*(energy.min()/minimum-1))))
    return boundaries, sensitivity


def read_runs():
    """Keep the 30 replicate costs behind every plotted average, in trial order."""
    groups = {}
    with (OUT/"trials.csv").open(encoding="utf-8", newline="") as f:
        for r in csv.DictReader(f):
            key = "|".join((r["profile"], r["world"], r["noise"], f'{float(r["speed"]):.1f}'))
            values = groups.setdefault(key, {}).setdefault(r["model"], [None]*30)
            idx = int(r["repeat"]) - 1
            assert 0 <= idx < 30 and values[idx] is None
            values[idx] = float(r["loss"])
    assert len(groups) == 162
    for runs in groups.values():
        assert set(runs) == {"theory", "poly", "forest"}
        assert all(v is not None and v >= 0 for a in runs.values() for v in a)
    return groups


def build():
    boundaries, sensitivity = grids()
    save_table("frontier.csv", boundaries)
    save_table("resolution.csv", sensitivity)
    sim = json.loads((OUT/"experiment.json").read_text(encoding="utf-8"))
    assert len(sim["demos"]) == 3*2*3*9 and len(sim["summary"]) == 3*2*3*9*3
    snapshot = dict(runs=read_runs(), profiles=PROFILES, frontier=boundaries, resolution=sensitivity,
                    demos=sim["demos"], summary=sim["summary"])
    template = (WEB/"base.html").read_text(encoding="utf-8")
    for token, source in [("REPORT", "paper.html"), ("CSS", "style.css"), ("SCRIPT", "app.js")]:
        content = (WEB/source).read_text(encoding="utf-8")
        extras = {"SCRIPT": ["surface.js", "replicates.js", "pace.js"],
                  "CSS": ["surface.css", "replicates.css"]}
        for name in extras.get(token, []):
            content += "\n" + (WEB/name).read_text(encoding="utf-8")
        template = template.replace("@@"+token+"@@", content)
    payload = json.dumps(snapshot, allow_nan=False, separators=(",", ":"))
    page = template.replace("@@DATA@@", payload.replace("</", "<\\/"))
    assert "@@" not in page
    (ROOT/"index.html").write_text(page, encoding="utf-8", newline="\n")
    print("Built index.html,", len(sim["demos"]), "demo curves and", len(boundaries), "pace options.")


if __name__ == "__main__":
    if "--web-only" not in sys.argv:
        subprocess.run([sys.executable, "-B", "experiment.py"], cwd=ROOT, check=True)
    build()
