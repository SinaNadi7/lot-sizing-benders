# Problem and method

## Problem

A plant makes one product over $T$ periods. The production plan is fixed before demand is known and is the same in every scenario. Demand is then revealed, and each period ends with either inventory or out-of-stock units. The goal is the plan with the lowest expected cost.

| Symbol | Meaning |
|---|---|
| $c_t$, $e_t$ | production cost per unit, set-up cost |
| $\alpha_s$ | probability of scenario $s$ |
| $D_{t,s}$ | demand |
| $g_{t,s}$, $h_{t,s}$ | out-of-stock and inventory cost per unit |
| $x_t$, $P_t$ | production quantity and set-up decision (first stage) |
| $I^+_{t,s}$, $I^-_{t,s}$ | inventory and out-of-stock units (second stage) |

## Extensive form

$$
\begin{aligned}
\min\ & \sum_t (c_t x_t + e_t P_t) + \sum_s \alpha_s \sum_t (h_{t,s} I^+_{t,s} + g_{t,s} I^-_{t,s}) \\
\text{s.t.}\ & x_t + (I^+_{t-1,s} - I^-_{t-1,s}) - (I^+_{t,s} - I^-_{t,s}) = D_{t,s} && \forall t,s \\
& x_t \le M P_t && \forall t \\
& x, I^+, I^- \ge 0,\quad P_t \in \{0,1\}
\end{aligned}
$$

There is no inventory at the start. $M$ is the largest total demand over all scenarios. Producing more than that leaves inventory at the end of every scenario, so reducing the last production run would lower the cost.

## Instance generation

There is no real data behind the project. Each instance is drawn at random from uniform distributions:

| Data | Range | Drawn for |
|---|---|---|
| Production cost $c_t$ | 1 to 100 | each period |
| Set-up cost $e_t$ | 100 to 1000 | each period |
| Demand $D_{t,s}$ | 10 to 1000 | each period and scenario |
| Out-of-stock cost $g_{t,s}$ | 1 to 100 | each period and scenario |
| Inventory cost $h_{t,s}$ | 1 to 100 | each period and scenario |

All scenarios are equally likely, so $\alpha_s = 1/S$, where $S$ is the number of scenarios. All draws are independent: demand has no trend or seasonality, and there is no link between periods.

An instance is defined by the number of periods, the number of scenarios and the random seed. The same three values always give the same instance.

## Benders decomposition

### Idea

The extensive form has a copy of the inventory variables for every scenario, so it grows with the number of scenarios. However, the scenarios are only connected through the production plan $x$. Once $x$ is fixed, each scenario can be solved separately.

Benders decomposition uses this by splitting the problem in two:

- The **master problem** chooses the plan $x$ and the set-ups $P$. It does not contain the inventory variables. Instead, it has a variable $\phi_s$ that estimates the second-stage cost of scenario $s$.
- The **subproblems** take the plan from the master and compute its real second-stage cost, one scenario at a time.

At first the master knows nothing about the second stage and its estimates are too low. The subproblems correct them by sending back linear constraints, called **cuts**. This repeats until the estimates are right for the best plan.

### Subproblem

For a fixed plan $x^\star$, the second-stage cost of scenario $s$ is

$$
\begin{aligned}
f_s(x^\star) = \min\ & \sum_t (h_{t,s} I^+_{t,s} + g_{t,s} I^-_{t,s}) \\
\text{s.t.}\ & (I^+_{t-1,s} - I^-_{t-1,s}) - (I^+_{t,s} - I^-_{t,s}) = D_{t,s} - x^\star_t && \forall t \\
& I^+_{t,s}, I^-_{t,s} \ge 0 && \forall t
\end{aligned}
$$

With one dual variable $y_{t,s}$ for each balance constraint, the dual is

$$
\begin{aligned}
f_s(x^\star) = \max\ & \sum_t (D_{t,s} - x^\star_t)\, y_{t,s} \\
\text{s.t.}\ & -h_{t,s} \le y_{t,s} - y_{t+1,s} \le g_{t,s} && \forall t
\end{aligned}
$$

where $y_{T+1,s} = 0$. Both problems have the same optimal value. The code solves the dual because its solution gives the cut directly.

The value $y_{t,s}$ tells how much the second-stage cost changes if demand in period $t$ increases by one unit. It is positive when the extra unit adds to a shortage and negative when it uses up inventory.

### From a dual solution to a cut

The plan $x^\star$ appears only in the objective of the dual, not in its constraints. A dual solution $y$ found for one plan is therefore feasible for every other plan $x$. Since the dual is a maximization problem, any feasible solution gives a value that is at most the optimum:

$$
f_s(x) \ge \sum_t (D_{t,s} - x_t)\, y_{t,s} \qquad \text{for every } x
$$

The right side is linear in $x$, so it can be added to the master as a constraint on $\phi_s$. For the plan $x^\star$ that produced it, the cut gives the exact second-stage cost. For other plans it gives a lower bound.

These are called optimality cuts. Benders decomposition can also need feasibility cuts, for plans that make a subproblem infeasible. That cannot happen here, because any shortage can be covered by out-of-stock units.

### Master problem

With the cuts collected so far, the multi-cut master problem is

$$
\begin{aligned}
\min\ & \sum_t (c_t x_t + e_t P_t) + \sum_s \alpha_s \phi_s \\
\text{s.t.}\ & \phi_s \ge \sum_t (D_{t,s} - x_t)\, y^i_{t,s} && \forall s, i \\
& x_t \le M P_t && \forall t \\
& x_t, \phi_s \ge 0,\quad P_t \in \{0,1\}
\end{aligned}
$$

where $y^i_{t,s}$ is the dual solution found for the $i$-th plan. The constraint $\phi_s \ge 0$ is valid because the second-stage cost is never negative.

### Multi-cut and single-cut

The version above is **multi-cut**: every scenario has its own estimate $\phi_s$ and its own cut.

**Single-cut** has one estimate $\phi$ for the expected second-stage cost. The objective contains $\phi$ instead of $\sum_s \alpha_s \phi_s$, and the scenario cuts are combined into one, weighted by their probabilities:

$$
\phi \ge \sum_s \alpha_s \sum_t (D_{t,s} - x_t)\, y_{t,s}
$$

| | Multi-cut | Single-cut |
|---|---|---|
| Estimates in the master | one per scenario | one in total |
| Cuts per iteration | up to one per scenario | at most one |
| Size of the master | grows quickly | stays small |
| Information per iteration | cost of each scenario | only the average cost |
| Iterations needed | fewer | more |

Both versions find the same optimal cost.

## Implementation

The textbook version of Benders solves the master, adds cuts, and solves the master again from the beginning. Here the master is solved **only once**. $P_t$ is binary from the start, and the cuts are added while Gurobi is running its branch and bound, through a callback.

1. Gurobi starts branch and bound on the master, which has no cuts yet.
2. Whenever it finds a candidate solution $(x^\star, P^\star, \phi^\star)$ with binary $P^\star$, it calls the callback.
3. The callback solves the dual LP of every scenario for $x^\star$. This gives the real second-stage costs and the dual solutions.
4. If an estimate in $\phi^\star$ is lower than the real cost, the callback adds the cut that corrects it. Gurobi then rejects the candidate and continues in the same tree, so the work done so far is kept.
5. The plan $x^\star$ itself is still feasible, only its estimated cost was wrong. If it is the best plan so far, the callback gives it back to Gurobi with its real cost.
6. Gurobi stops when the gap between the bounds is small enough or the time limit is reached.

The two bounds are:

- **Lower bound:** Gurobi's bound on the master. The master contains only some of the possible cuts, so it can underestimate the cost but never overestimate it.
- **Upper bound:** the real cost of the best plan found so far.

The cuts are added as **lazy constraints**. This tells Gurobi that the model it sees is incomplete, so it does not use reductions that would be wrong once more cuts arrive.

The dual LPs are built once. Only their objective changes from one candidate to the next, so Gurobi can start each solve from the previous solution.
