from time import perf_counter

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from instance import Result


class Subproblems:
    """Dual of the second stage, one LP per scenario.

    x only appears in the objective, so the LPs are built once and reused.
    """

    def __init__(self, inst, env):
        self.inst = inst
        self.models = []
        for s in range(inst.nS):
            m = gp.Model(env=env)
            m.Params.Threads = 1
            m.ModelSense = GRB.MAXIMIZE
            y = m.addVars(inst.nT, lb=-GRB.INFINITY).select()
            for t in range(inst.nT):
                diff = y[t] - (y[t + 1] if t + 1 < inst.nT else 0)
                m.addConstr(diff >= -inst.h[t, s])
                m.addConstr(diff <= inst.g[t, s])
            self.models.append((m, y))

    def solve(self, x_val):
        """Return the cost f[s] and dual solution y[t, s] of every scenario."""
        f = np.zeros(self.inst.nS)
        y_val = np.zeros((self.inst.nT, self.inst.nS))
        for s, (m, y) in enumerate(self.models):
            m.setAttr("Obj", y, (self.inst.D[:, s] - x_val).tolist())
            m.optimize()
            if m.Status != GRB.OPTIMAL:
                raise RuntimeError(f"subproblem {s}: Gurobi status {m.Status}")
            f[s] = m.ObjVal
            y_val[:, s] = m.getAttr("X", y)
        return f, y_val

    def dispose(self):
        for m, _ in self.models:
            m.dispose()


def solve_benders(inst, cuts="multi", mip_gap=1e-6, time_limit=GRB.INFINITY):
    """Benders decomposition with cuts added in a Gurobi callback.

    cuts="multi" uses one phi and one cut per scenario.
    cuts="single" uses one phi and one cut for the expected second-stage cost.

    One iteration means checking one candidate solution of the master.
    """
    if cuts not in ("multi", "single"):
        raise ValueError("cuts must be 'multi' or 'single'")

    start = perf_counter()
    T = range(inst.nT)
    c, e, D, alpha = inst.c, inst.e, inst.D, inst.alpha

    # weight[k, s] is the share of scenario s in phi[k]
    if cuts == "multi":
        weight, phi_cost = np.eye(inst.nS), alpha
    else:
        weight, phi_cost = alpha[None, :], np.ones(1)

    lower, upper = [], []
    best_x = None
    new_solution = None  # better plan that Gurobi does not know yet

    with gp.Env(params={"OutputFlag": 0}) as env, gp.Model(env=env) as m:
        x = m.addVars(T, name="x").select()
        P = m.addVars(T, vtype=GRB.BINARY, name="P").select()
        phi = m.addVars(len(phi_cost), name="phi").select()  # costs are >= 0
        m.addConstrs(x[t] <= inst.big_m * P[t] for t in T)
        m.setObjective(
            gp.LinExpr(c, x) + gp.LinExpr(e, P) + gp.LinExpr(phi_cost, phi)
        )
        sub = Subproblems(inst, env)

        def callback(model, where):
            nonlocal best_x, new_solution

            if where == GRB.Callback.MIPSOL:
                x_val = np.array(model.cbGetSolution(x))
                P_val = np.round(model.cbGetSolution(P))
                phi_val = model.cbGetSolution(phi)
                f, y_val = sub.solve(x_val)

                # Add a cut wherever phi is below the real second-stage cost
                phi_real = weight @ f
                const = weight @ (D * y_val).sum(axis=0)
                slope = y_val @ weight.T
                for k in range(len(phi)):
                    if phi_real[k] > phi_val[k] + 1e-7 * max(1, phi_real[k]):
                        model.cbLazy(phi[k] >= const[k] - gp.LinExpr(slope[:, k], x))

                cost = c @ x_val + e @ P_val + alpha @ f
                if best_x is None or cost < upper[-1]:
                    best_x = x_val
                    new_solution = np.concatenate([x_val, P_val, phi_real])
                bound = model.cbGet(GRB.Callback.MIPSOL_OBJBND)
                lower.append(max([0, bound, *lower[-1:]]))
                upper.append(min([cost, *upper[-1:]]))

            elif where == GRB.Callback.MIPNODE and new_solution is not None:
                # The cuts reject a candidate whose phi is too low. The same plan
                # with its real cost is feasible, so give it back to Gurobi.
                model.cbSetSolution(x + P + phi, new_solution.tolist())
                new_solution = None

        m.Params.LazyConstraints = 1
        m.Params.MIPGap = mip_gap
        m.Params.TimeLimit = max(0, time_limit - (perf_counter() - start))
        m.optimize(callback)
        if m.Status not in (GRB.OPTIMAL, GRB.TIME_LIMIT):
            raise RuntimeError(f"master: Gurobi status {m.Status}")
        if best_x is None:
            raise RuntimeError("Benders stopped before finding a plan")
        lower[-1] = max(lower[-1], m.ObjBound)
        sub.dispose()

    return Result(upper[-1], lower[-1], best_x, perf_counter() - start, lower, upper)
