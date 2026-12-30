from time import perf_counter

import gurobipy as gp
import numpy as np
from gurobipy import GRB

from instance import Result


def solve_extensive_form(inst, mip_gap=1e-6, time_limit=GRB.INFINITY):
    """Solve the lot-sizing problem with every scenario in one MIP."""
    start = perf_counter()
    T, S = range(inst.nT), range(inst.nS)
    c, e, D, g, h, alpha = inst.c, inst.e, inst.D, inst.g, inst.h, inst.alpha

    with gp.Env(params={"OutputFlag": 0}) as env, gp.Model(env=env) as m:
        m.Params.MIPGap = mip_gap
        x = m.addVars(T, name="x")
        P = m.addVars(T, vtype=GRB.BINARY, name="P")
        Ip = m.addVars(T, S, name="Ip")  # inventory
        In = m.addVars(T, S, name="In")  # out of stock

        for s in S:
            for t in T:
                prev = Ip[t - 1, s] - In[t - 1, s] if t > 0 else 0
                m.addConstr(prev + x[t] - D[t, s] == Ip[t, s] - In[t, s])
        m.addConstrs(x[t] <= inst.big_m * P[t] for t in T)

        m.setObjective(
            gp.quicksum(c[t] * x[t] + e[t] * P[t] for t in T)
            + gp.quicksum(
                alpha[s] * (h[t, s] * Ip[t, s] + g[t, s] * In[t, s])
                for t in T
                for s in S
            )
        )
        m.Params.TimeLimit = max(0, time_limit - (perf_counter() - start))
        m.optimize()
        if m.Status not in (GRB.OPTIMAL, GRB.TIME_LIMIT):
            raise RuntimeError(f"extensive form: Gurobi status {m.Status}")
        if m.SolCount == 0:
            raise RuntimeError("extensive form stopped before finding a plan")
        x_val = np.array([x[t].X for t in T])
        return Result(m.ObjVal, m.ObjBound, x_val, perf_counter() - start)
