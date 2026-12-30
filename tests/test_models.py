# All instances here are small enough for Gurobi's free licence.
import numpy as np
import pytest

from benders import solve_benders
from extensive_form import solve_extensive_form
from instance import Instance, generate_instance

TOL = 2e-6  # all methods stop at a 1e-6 gap


def plan_cost(inst, x):
    """Expected cost of plan x, without a solver."""
    net = np.cumsum(x[:, None] - inst.D, axis=0)
    second_stage = inst.h * np.maximum(net, 0) + inst.g * np.maximum(-net, 0)
    return inst.c @ x + inst.e @ (x > 1e-6) + second_stage.sum(axis=0) @ inst.alpha


@pytest.mark.parametrize("cuts", ["multi", "single"])
@pytest.mark.parametrize(
    "nT, nS, seed", [(1, 1, 0), (1, 10, 1), (6, 1, 2), (5, 8, 3), (8, 50, 4), (12, 20, 100)]
)
def test_benders_equals_extensive_form(nT, nS, seed, cuts):
    inst = generate_instance(nT, nS, seed)
    ext = solve_extensive_form(inst)
    benders = solve_benders(inst, cuts)
    assert benders.gap <= TOL
    assert benders.obj == pytest.approx(ext.obj, rel=TOL)
    assert benders.bound <= ext.obj * (1 + TOL)
    assert plan_cost(inst, benders.x) == pytest.approx(benders.obj, rel=TOL)
    assert plan_cost(inst, ext.x) == pytest.approx(ext.obj, rel=TOL)


@pytest.mark.parametrize("cuts", ["multi", "single"])
def test_unequal_probabilities(cuts):
    inst = generate_instance(4, 3, seed=5)
    inst.alpha = np.array([0.7, 0.2, 0.1])
    ext = solve_extensive_form(inst)
    assert solve_benders(inst, cuts).obj == pytest.approx(ext.obj, rel=TOL)


@pytest.mark.parametrize("cuts", ["multi", "single"])
def test_bounds(cuts):
    inst = generate_instance(8, 20)
    optimum = solve_extensive_form(inst).obj
    res = solve_benders(inst, cuts)
    assert max(res.lower) <= optimum * (1 + TOL)
    assert min(res.upper) >= optimum * (1 - TOL)
    assert np.all(np.diff(res.lower) >= -TOL * optimum)
    assert np.all(np.diff(res.upper) <= 0)
    assert res.upper[-1] == pytest.approx(res.lower[-1], rel=TOL)


@pytest.mark.parametrize("g, expected", [(5, 210), (1, 100)])
def test_by_hand(g, expected):
    # One period, demand 100. Producing costs 10 + 2 * 100 = 210,
    # producing nothing costs 100 * g.
    inst = Instance(
        c=np.array([2.0]),
        e=np.array([10.0]),
        D=np.array([[100.0]]),
        g=np.array([[float(g)]]),
        h=np.array([[1.0]]),
        alpha=np.array([1.0]),
    )
    assert solve_extensive_form(inst).obj == pytest.approx(expected)
    assert solve_benders(inst, "multi").obj == pytest.approx(expected)
    assert solve_benders(inst, "single").obj == pytest.approx(expected)


def test_no_plan_in_time_is_an_error():
    with pytest.raises(RuntimeError):
        solve_benders(generate_instance(12, 20), time_limit=0)
