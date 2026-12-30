from dataclasses import dataclass, field

import numpy as np


@dataclass
class Instance:
    c: np.ndarray  # production cost, by period
    e: np.ndarray  # setup cost, by period
    D: np.ndarray  # demand, period x scenario
    g: np.ndarray  # out-of-stock cost, period x scenario
    h: np.ndarray  # inventory cost, period x scenario
    alpha: np.ndarray  # scenario probabilities

    @property
    def nT(self):
        return self.D.shape[0]

    @property
    def nS(self):
        return self.D.shape[1]

    @property
    def big_m(self):
        # Producing more than the largest total demand is never worth it:
        # the extra units only add production and inventory cost.
        return self.D.sum(axis=0).max()


@dataclass
class Result:
    obj: float  # cost of the best plan found
    bound: float  # proven lower bound
    x: np.ndarray
    time: float  # seconds, including model building
    # Benders only: best bounds after each iteration
    lower: list = field(default_factory=list)
    upper: list = field(default_factory=list)

    @property
    def gap(self):
        return max(0, self.obj - self.bound) / self.obj


def generate_instance(nT, nS, seed=100):
    rng = np.random.RandomState(seed)
    return Instance(
        c=rng.uniform(1, 100, nT),
        e=rng.uniform(100, 1000, nT),
        D=rng.uniform(10, 1000, (nT, nS)),
        g=rng.uniform(1, 100, (nT, nS)),
        h=rng.uniform(1, 100, (nT, nS)),
        alpha=np.ones(nS) / nS,
    )
