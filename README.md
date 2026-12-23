# SwimSmart

How much extra energy does a different stroke rate cost at the same swimming speed? This interactive simulation compares an analytic formula, cubic regression and a random forest across three virtual swimmer profiles. All measurements are synthetic.

[简体中文](README.zh-CN.md) · [Research paper](Research.pdf) · [Mathematical model](MODEL.md) · [Experiment results](results/pooled.csv)

![SwimSmart stroke lab showing energy cost and cadence at a fixed speed](assets/preview.png)

## Open the lab

Download the repository ZIP, extract it, and open `index.html` in a browser. The page works offline. All charts, CSV exports and the printable report run without installing Python. GitHub's file viewer displays the HTML source. To host the interactive study on GitHub Pages, select the repository root as the publishing source.

- **Stroke lab** lets you change cadence while keeping speed fixed. Try profile A at 1.4 m/s under *Paper assumptions*. The modeled minimum occurs near 38.99 cycles/min. The band from about 36.92 to 41.18 cycles/min costs at most 1% extra. Switch to *Shifting preference* and look for the new minimum. Play five cycles to compare the time and distance at different rates.
- **Energy map** shows the percent above the minimum energy cost for each speed. Each row has its own 0% reference. Follow the low-cost region across speeds, then inspect a single speed on the cost curve.
- **Noise study** displays all 30 runs and their averages. Click a bar to inspect the same run across models. See whether the closest fit to the cost curve also picks the best cadence.
- **Pace trade-off** finds the lowest modeled energy at a minimum speed or the shortest time under an energy budget. The calculation uses the simulator's exact parameters.
- **Research paper** describes the fixed experiment and its limitations. Changing controls leaves the paper unchanged.

![Analysis of speed, cadence and simulated energy cost](assets/analysis.png)

## What changes when the formula is wrong?

Under the original assumptions, the analytic formula has the exact solution by construction. In a second simulation, preferred cadence varies with speed. The analytic formula keeps its original assumptions while both regressions learn from the shifted data.

The table gives **mean extra energy at the selected cadence**, relative to the true constrained minimum at the same speed. Each cell averages 810 decisions across three profiles, nine test speeds and 30 repetitions in the shifted simulation.

| Training cost noise | Original formula | Cubic regression | Random forest |
| --- | ---: | ---: | ---: |
| 0% | 0.75% | 0.13% | 0.81% |
| 3% | 0.75% | 0.20% | 1.18% |
| 8% | 0.75% | 0.60% | 1.91% |

The cubic fit had the smallest mean loss at all three noise levels in this specific simulation. Its advantage narrowed as training costs became noisier. The formula ignores training observations, so its results stay fixed. The [pooled results](results/pooled.csv) include both simulations and the fraction of choices within 1% of minimum cost.

## Experimental design

1. **Define feasible strokes.** One complete front crawl cycle includes both arms. At speed v in m/s and cadence R in cycles/min, each cycle covers 60v/R metres. [physics.py](physics.py) intersects the cadence and length limits and solves for minimum energy per metre within that interval. The [model notes](MODEL.md) derive the solution, the 1% band and the speed-dependent shift.
2. **Hold out speeds.** [experiment.py](experiment.py) fits each profile and simulation separately. Each training set contains 11 feasible rates at each of ten speeds from 0.95 to 1.85 m/s, spaced by 0.10 m/s. Tests use 61 feasible rates at nine intermediate speeds from 1.00 to 1.80 m/s in the same increments. Regressions use only speed and cadence. Clean test costs measure interpolation within a profile.
3. **Perturb training costs.** For a fractional coefficient of variation q of 0, 0.03 or 0.08, training costs are multiplied by exp(σz − σ²/2), where σ² = ln(1 + q²) and z is standard normal. This factor has mean one. Each profile uses a reproducible stream seeded by 42 and the profile letter code. Matching draws across noise levels and simulations keep comparisons paired. Zero-noise repeats are identical, so the code reuses the fit.
4. **Select a cadence.** Cubic regression standardizes both inputs, expands all terms through degree three and fits least squares with an intercept. The random forest uses raw inputs, 100 trees, seed 42 and one worker. Each selects the lowest predicted cost among 61 candidates. For ties within relative tolerance 10⁻¹², the code takes the middle tied rate, choosing the lower middle for even counts. The analytic method chooses a continuous rate. [Resolution checks](results/resolution.csv) isolate the cost of using a finite grid.
5. **Evaluate the decision.** The simulator computes the clean cost of the selected rate. Excess cost is 100 × (chosen cost / minimum cost − 1) percent. A hit means at most 1% excess. The separate pace calculation in [build.py](build.py) compares 106 speeds from 0.80 to 1.85 m/s. A speed remains on the Pareto frontier if no faster grid point costs as little or less per metre.

## Reproduce the experiment

Use Python 3.13 and a fresh virtual environment. Activate it and run these commands from the repository root.

```sh
python -m pip install -r requirements.txt
python build.py
python -m unittest -v
```

Only dependency installation needs the network. The full build replaces generated CSV, JSON and HTML files. After editing [web/](web/), use `python build.py --web-only` to reuse saved fits. The browser evaluates continuous rate choices with the same equation as Python. Model curves come from the first replicate. When assumptions change, review the report and examples, then print a new PDF from the paper tab.

The tests check the formula, constrained solution, boundaries, benchmark table, Pareto dominance, train/test separation, noise pairing, choice rules, scores and grid sensitivity. Floating-point results may vary slightly by platform.

| File | Contents |
| --- | --- |
| [samples.csv](results/samples.csv) | 1,980 training rows from the first replicate, with clean and noisy cost |
| [trials.csv](results/trials.csv) | 14,580 decisions across 3 profiles × 2 simulations × 3 noise levels × 9 speeds × 30 runs × 3 methods |
| [summary.csv](results/summary.csv) | 486 groups, each averaging 30 decisions at one test speed |
| [pooled.csv](results/pooled.csv) | 18 groups, each averaging 810 decisions for one simulation, noise level and method |
| [experiment.json](results/experiment.json) | 162 first-replicate comparisons and both summary tables |
| [resolution.csv](results/resolution.csv) | Best achievable loss for five candidate grid sizes per profile, simulation and test speed |
| [frontier.csv](results/frontier.csv) | Optimal cadence, cost and Pareto status at each speed for all six profile and simulation combinations |

**Reading the columns.** `truth`, `observed`, `cost`, `minimum`, `mae` and `rmse` use J/m. `rate`, `best` and absolute `rate_error` use cycles/min. `loss`, `grid_loss` and the 90th percentile `p90` use percent excess cost. The binary `hit` flag becomes a percentage in summaries. Each curve has its own mean absolute error (MAE) and root mean squared error (RMSE) over 61 rates. Summaries average these curve-level metrics.

## Scope and credit

The baseline follows the manuscript cited in [MODEL.md](MODEL.md). The shifted preference, profiles, noise model and 1% tolerance are experimental choices. Repeated simulations describe these three profiles only. No participant measurements enter the project. Starts, turns, fatigue and duration-dependent power limits fall outside the model. The simulation provides no individual training or medical guidance.

AI assisted with code, the interface and written explanations.
