# Settings for run_experiments.py

PERIODS = [10, 20, 50]
SCENARIOS = [100, 200, 500]
SEED = 100

MIP_GAP = 1e-6  # same for all methods
TIME_LIMIT = 300  # seconds, for each method on each instance

# Used if the file exists and GRB_LICENSE_FILE is not already set.
# Path is relative to the project folder.
LICENSE_FILE = ".lic/gurobi.lic"
