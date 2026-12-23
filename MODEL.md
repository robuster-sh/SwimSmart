# SwimSmart | Where the optimum comes from

**At one speed, how much does the choice of stroke cadence matter?** In this simulation the answer depends on an explicit assumption about energy efficiency. The derivation below lets you check the computer's answer with a calculator. All profiles and measurements are synthetic. This study provides no individual training or health guidance.

## 1. Count cycles before estimating energy

A complete front crawl cycle includes both arm actions. For example, 40 cycles/min at 2.1 m/cycle gives 1.4 m/s. Counting each arm separately without adjusting the distance per count would double the estimated speed.

| Symbol | Meaning | Unit |
| --- | --- | --- |
| $R$, $r$ | Cadence per minute and per second, $r=R/60$ | cycles/min, cycles/s |
| $L$, $v$ | Distance per cycle and steady speed | m/cycle, m/s |
| $P_0$, $P$ | Baseline and total modeled metabolic power | W or J/s |
| $K$ | Coefficient in the drag force $F_D=Kv^2$ | kg/m |
| $\eta$, $\eta_{\max}$ | Effective efficiency and its upper bound | dimensionless |
| $C$, $E$ | Energy per metre and energy for the segment | J/m, J |
| $d$, $T$ | Steady segment distance and duration | m, s |
| $R_0$, $L_0$, $v_0$ | Reference cadence, length and speed | cycles/min, m/cycle, m/s |
| $a$, $b$ | Penalties for changing cadence and length | dimensionless |

Equations 1–3 of the supplied manuscript give

$$
v = rL = \frac{RL}{60}, \qquad P = P_0 + \frac{Kv^3}{\eta},
\qquad C=\frac{P}{v}=\frac{P_0}{v}+\frac{Kv^2}{\eta}.
$$

The drag force times speed gives mechanical power. Dividing by effective efficiency gives the corresponding metabolic power. At constant speed, $T=d/v$ and $E=dC$. Elapsed time alone cannot identify metabolic cost. If we calculate $L$ from $v$ and $R$, recovering the original speed merely checks arithmetic.

## 2. A benchmark with no cadence preference

Suppose $\eta=\eta_0$ is constant. Differentiating $C$ with respect to speed gives $-P_0/v^2 + 2Kv/\eta_0$. With positive parameters the second derivative is positive, so the unique unconstrained cost-minimizing speed and its cost ratio are

$$
v_e = \left(\frac{P_0\eta_0}{2K}\right)^{1/3},
\qquad u=v/v_e,\qquad
\frac{C(v)}{C(v_e)}=\frac{2/u+u^2}{3}.
$$

At half that speed the ratio is 1.4167. The longer time spent paying the baseline cost outweighs the reduction in drag. At any fixed speed every feasible cadence and length pair has the same cost. This benchmark checks equations 6–7 and Table 2. Setting both penalties to zero in the cost function reproduces it. The cadence solver below requires positive penalties.

## 3. Give technique a role

The manuscript uses equation 9 as a hypothetical efficiency law. Each profile has its own reference speed $v_0=R_0 L_0/60$. Define $x=\ln(R/R_0)$ and $s=\ln(v/v_0)$. Since $L=60v/R$, the log length ratio is $s-x$. Each logarithm acts on a dimensionless ratio.

The simulation evaluates two versions of the law.

| Case | Shift $\delta(v)$ | Interpretation |
| --- | --- | --- |
| **paper** | $0$ | The generating equation matches the analytic model. |
| **shift** | $0.13\tanh((v-1.24)/0.21)$ | An invented speed-dependent change in the reference cadence. Both speed constants have units of m/s. |

$$
Q(x) = a(x-\delta)^2 + b(s-x)^2, \qquad
\eta = \eta_{\max}\exp[-Q(x)].
$$

At fixed $v$, minimizing cost means maximizing efficiency, or equivalently minimizing $Q$. Setting $Q'(x)=2a(x-\delta)-2b(s-x)$ to zero gives

$$
x_f=\frac{a\delta+bs}{a+b},\qquad
R_f=R_0 \exp(x_f),\qquad L_f=60v/R_f.
$$

Since $Q''=2(a+b)>0$, this is the unique unconstrained minimum. With $\delta=0$, the solution reduces to equation 10,

$$
R_f=R_0(v/v_0)^{b/(a+b)},\qquad L_f=L_0(v/v_0)^{a/(a+b)}.
$$

A stronger cadence penalty $a$ keeps cadence closer to its reference. In the shifted simulation the reference cadence becomes $R_0\exp(\delta)$. The **theory** competitor always uses $\delta=0$. The evaluator knows which equation generated the data, so it can measure the cost of acting on a mistaken assumption.

## 4. Apply feasibility limits

The profiles below are deliberately chosen examples in [physics.py](physics.py). The code uses the key **eta** for $\eta_{\max}$.

| Profile | $P_0$ | $K$ | $\eta_{\max}$ | $R_0$ | $L_0$ | $a$ | $b$ | Cadence bounds | Length bounds |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: | --- | --- |
| A | 155 | 23 | 0.23 | 38 | 2.10 | 2.6 | 2.6 | 24–58 | 1.35–2.40 |
| B | 185 | 26 | 0.20 | 44 | 1.80 | 4.0 | 1.5 | 28–65 | 1.25–2.10 |
| C | 135 | 19 | 0.24 | 34 | 2.35 | 1.4 | 4.5 | 21–53 | 1.45–2.65 |

Intersect the two sets of limits at the target speed.

$$
R_{\rm low}=\max(R_{\min},60v/L_{\max}),\qquad
R_{\rm high}=\min(R_{\max},60v/L_{\min}).
$$

An empty intersection means no feasible pair exists. Otherwise clip $R_f$ to this interval to obtain $R_*$ and set $L_*=60v/R_*$. Clipping works because $Q$ is convex in log cadence and the allowed interval is connected.

**Try profile A.** At 1.40 m/s the paper case allows 35–58 cycles/min. The solution is about 38.99 cycles/min, 2.155 m/cycle and 307.39 J/m. At 1.80 m/s the free solution is 44.21 cycles/min, which would require a length beyond 2.40 m/cycle. The constrained choice is 45 cycles/min.

## 5. Measure the price of a near miss

Let $B=P_0/v$, $C_f=C(v,R_f)$ and $C_*=C(v,R_*)$. Completing the square in $Q$ gives

$$
C(v,R)-B = (C_f-B)\exp\left((a+b)\ln^2(R/R_f)\right).
$$

To find all feasible rates within a fraction $\epsilon$ of the minimum, solve $C(v,R)\leq(1+\epsilon)C_*$. The allowed log-distance from $R_f$ is

$$
h=\sqrt{\frac{\ln\left(((1+\epsilon)C_*-B)/(C_f-B)\right)}{a+b}}.
$$

Intersect $[R_f e^{-h},R_f e^h]$ with the feasible interval. For profile A at 1.40 m/s in the paper case, the 1% band spans roughly 36.92–41.18 cycles/min. The band describes the assumed cost surface. It has no probability or confidence level.

[experiment.py](experiment.py) evaluates each chosen cadence $\hat R$ by its excess cost $100(C(v,\hat R)/C_*-1)$ percent in the generating case. The analytic method selects a continuous rate and the learned models choose among 61 rates. [Resolution checks](results/resolution.csv) isolate the cost of that finite grid. Random variation enters simulated training costs only. Testing at different speeds from the same profile examines interpolation, with no evidence of transfer to real swimmers.

## 6. Compare different speeds

The two objectives in equation 4 favor faster speeds and lower costs. For each speed from 0.80 to 1.85 m/s in steps of 0.01, [build.py](build.py) first finds the constrained minimum cost. A faster point that costs no more eliminates a slower point. The remaining [Pareto points](results/frontier.csv) describe trade-offs on this discrete speed grid. To apply equation 5, filter to speeds meeting the minimum requirement and choose the lowest cost among those that remain. That answer can differ from the optimum at exactly the requested speed.

## What this study can establish

The manuscript discusses measured joint feasibility limits and duration-dependent power ceilings. Here the bounds are fixed, and no fatigue, starts, turns, underwater phases or metabolic power ceilings are simulated. The shifted law, virtual profiles, noise model and 1% threshold are choices for this experiment. The paper case gives the analytic competitor the generating equation by construction. The shifted case asks how robust that advantage is.

[Tests](test_physics.py) check the manuscript's benchmark, compare the solution with independent numerical minimization and verify the frontier by pairwise comparisons. These checks establish mathematical consistency within this simulation. Assessing any effects on real athletes would require separate physiological measurements and independent trials.

**Reference.** *Mathematical Modeling of Stroke Rate and Stroke Length for Swimming Speed and Energy Efficiency*, revised manuscript, sections 3–5, equations 1–10 and Tables 1–2. The cited studies' participant counts supply no observations to this project.
