# EARM configuration

# General workflow configuration
NUM_TASKS = 30
NUM_VMS = 6
DEADLINE_FACTOR = 1.25
DISRUPTION_TIME_FRACTION = 0.35

# Legacy single-run seed.
# Used by main.py and run_discrete_event.py until the experiment runner
# replaces the single-run entry point.
SEED = 7

# Paired multi-seed GA/GWO experiment configuration
NUM_SEEDS = 30
SEED_START = 1
EXPERIMENT_SEEDS = tuple(
    range(SEED_START, SEED_START + NUM_SEEDS)
)
EXPERIMENT_METHODS = ("ga", "gwo")

# Optimizer settings
GA_POPULATION = 20
GA_GENERATIONS = 20
GWO_POPULATION = 20
GWO_ITERATIONS = 20

# Output settings for the forthcoming multi-seed experiment runner.
# The runner must create RESULTS_DIR if it does not already exist.
RESULTS_DIR = "results"
RESULTS_CSV = "results/earm_30_seed_results.csv"

# Discrete-event simulator experiment settings.
# These are consumed by run_discrete_event.py, not by the current
# metaheuristic failure sampler in earm/events.py.
EXPERIMENT = "E2"  # E1: no failure; E2/E3: configured VM failure
FAILURE_VM_ID = 0
FAILURE_TIME = 4.9374449177544015

# Multiple-seed experiment configuration
NUM_SEEDS = 30
SEED_START = 1
EXPERIMENT_METHODS = ("ga", "gwo")
RESULTS_CSV = "results/earm_30_seed_results.csv"
