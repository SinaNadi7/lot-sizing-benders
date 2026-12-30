# Benders Decomposition for Lot-Sizing under Uncertain Demand

A two-stage stochastic lot-sizing problem in Python and Gurobi, solved with the extensive form and with multi-cut and single-cut Benders decomposition.

- [docs/problem.md](docs/problem.md): the problem, the instances and the method
- [docs/result.md](docs/result.md): comparison of the methods

## Directory

```
src/instance.py             data and random instances
src/extensive_form.py       all scenarios in one MIP
src/benders.py              Benders decomposition with a callback
scripts/config.py           settings for the experiments
scripts/run_experiments.py  runs the comparison
tests/                      tests
results/                    tables and figures
docs/                       problem, method and results
```

In `results/`, `P` is the number of periods and `S` the number of scenarios:

- `comparison_P20.csv`: cost, gap, iterations and time
- `time_P20.png`: time by number of scenarios
- `bounds_P20_S200.png`: lower and upper bound by iteration

## Setup

Needs Python 3.11 or newer.

```bash
python3.14 -m venv .venv   # or another version from 3.11
source .venv/bin/activate
pip install -r requirements.txt
```

## Running

The tests and small instances work with the free licence that comes with `gurobipy`:

```bash
python -m pytest
python scripts/run_experiments.py --periods 12 --scenarios 10 20
```

The full comparison needs a full Gurobi licence, either at `.lic/gurobi.lic` or set with `GRB_LICENSE_FILE`. It takes about 10 minutes:

```bash
python scripts/run_experiments.py
```
