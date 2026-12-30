# Results

The extensive form is compared with multi-cut and single-cut Benders on nine instances. The model, the instances and the method are described in [problem.md](problem.md).

All methods use a relative gap of $10^{-6}$ and a time limit of 5 minutes. The seed is 100. Each time is from one run with Gurobi 14.0.0 on an Apple M4 Pro and includes building the models.

## Time

Time in seconds, with the number of iterations in brackets. One iteration means checking one candidate solution in the callback.

| Periods | Scenarios | Extensive form | Multi-cut | Single-cut |
|---:|---:|---:|---:|---:|
| 10 | 100 | 0.05 | 0.37 (27) | 1.62 (172) |
| 10 | 200 | 0.13 | 1.11 (28) | 3.01 (161) |
| 10 | 500 | 0.36 | 1.53 (25) | 8.04 (172) |
| 20 | 100 | 0.18 | 0.70 (46) | 6.35 (621) |
| 20 | 200 | 0.41 | 1.58 (51) | 13.55 (670) |
| 20 | 500 | 1.03 | 4.24 (52) | 33.61 (660) |
| 50 | 100 | 1.09 | 4.48 (98) | 68.27 (3880) |
| 50 | 200 | 1.12 | 5.10 (71) | 124.48 (4532) |
| 50 | 500 | 2.95 | 18.52 (75) | time limit (4591) |

Single-cut reached the time limit on the largest instance with a gap of 0.1%. In all other cases, the methods found the same cost within the gap.

![Time for 50 periods](../results/time_P50.png)

- **The extensive form was the fastest on every instance.** The second stage is simple, and Gurobi handles all scenarios together well.
- **Multi-cut took about 4 to 9 times as long as the extensive form.** The number of iterations grew with the number of periods, but not with the number of scenarios.
- **Single-cut was the slowest.** Its cuts only describe the average over the scenarios, so it checked about 6 to 60 times more candidates than multi-cut. Every candidate requires one LP per scenario.

## Bounds

The figure shows the best lower and upper bound after each iteration, on a logarithmic iteration axis.

![Bounds for 20 periods and 200 scenarios](../results/bounds_P20_S200.png)

In the first iterations the master has few cuts, so the lower bound stays close to zero. It rises as the cuts improve the estimate of the second-stage cost. Multi-cut closes the gap in 51 iterations and single-cut in 670.

## Limitations

The data is random and there is no production capacity. The results compare the methods and do not describe a real plant. Each time comes from a single run, so small differences do not mean much.
