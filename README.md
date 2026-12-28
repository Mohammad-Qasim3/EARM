# EARM: Event-Triggered Adaptive Rescheduling Metaheuristic

EARM (Event-Triggered Adaptive Rescheduling Metaheuristic) is a Python-based research framework for studying dependency-aware selective rescheduling of scientific workflows in heterogeneous cloud computing environments.

The framework investigates how a workflow schedule can be repaired after a virtual machine (VM) failure while preserving completed work and limiting unnecessary changes to the existing schedule.

The current repository contains two separate execution paths:

1. **Metaheuristic-based rescheduling:** Generates an initial workflow schedule, injects a VM failure, identifies affected tasks, and compares Genetic Algorithm (GA) and Grey Wolf Optimizer (GWO)-inspired repair approaches.
2. **Discrete-event simulation:** Executes workflow tasks through an event queue and models VM failures, interrupted tasks, task restarts, and execution logs.

These paths are currently separate. The discrete-event simulator does not yet invoke the GA/GWO repair optimizers.

## 1. Framework objectives

The intended EARM framework considers four minimization objectives:

1. **Workflow makespan:** Total time required to complete the workflow.
2. **Recovery overhead:** Additional execution time associated with interrupted work and recovery.
3. **Schedule instability:** Changes to the existing schedule, including VM reassignment and task start-time shifts.
4. **Deadline violation:** Amount by which the workflow completion time exceeds its deadline.

The four-objective evaluation is part of the intended framework design. The current optimizer and metric interfaces are still being aligned; the implementation should not yet be interpreted as independently optimizing and validating all four objectives.

## 2. Current features

- Synthetic Directed Acyclic Graph (DAG) workflow generation.
- Workflow dependency representation and validation.
- Heterogeneous virtual machine modelling.
- HEFT-inspired initial workflow scheduling.
- Precedence-aware schedule decoding.
- Earliest-feasible-idle-gap allocation during schedule decoding.
- VM failure injection in the metaheuristic rescheduling path.
- Identification of completed, interrupted, and affected workflow tasks.
- Selective repair of affected unfinished tasks.
- Genetic Algorithm-based search.
- Discrete GWO-inspired search.
- Candidate schedule evaluation and nondominated-solution filtering.
- Discrete-event workflow execution using Python's `heapq` event queue.
- VM failure, task interruption, restart-from-beginning, and execution logging.

## 3. Project structure

```text
EARM/
│
├── earm/
│   ├── __init__.py
│   ├── workflow.py
│   ├── cloud.py
│   ├── models.py
│   ├── schedule.py
│   ├── events.py
│   ├── repair.py
│   ├── metrics.py
│   ├── simulator.py
│   ├── discrete_event.py
│   │
│   └── optimization/
│       ├── __init__.py
│       ├── common.py
│       ├── ga.py
│       └── gwo.py
│
├── experiments/
├── tests/
│
├── config.py
├── main.py
├── run_discrete_event.py
├── requirements.txt
└── README.md
```

### Main modules

| Module | Purpose |
|---|---|
| `workflow.py` | Creates and manages synthetic DAG workflows. |
| `cloud.py` | Defines heterogeneous VM configurations and execution-time calculations. |
| `models.py` | Contains workflow, VM, schedule, task-timing, and disruption data models. |
| `schedule.py` | Generates initial schedules and decodes task priorities and VM assignments. |
| `events.py` | Handles failure-event sampling for the metaheuristic execution path. |
| `repair.py` | Analyses disruption effects and identifies tasks requiring rescheduling. |
| `metrics.py` | Defines schedule evaluation metrics and objective values. |
| `simulator.py` | Coordinates initial scheduling, disruption analysis, and GA/GWO-based repair. |
| `discrete_event.py` | Implements event-driven workflow execution and failure handling. |
| `optimization/common.py` | Provides candidate generation, evaluation, dominance, and compromise-solution utilities. |
| `optimization/ga.py` | Implements the Genetic Algorithm-based repair search. |
| `optimization/gwo.py` | Implements the discrete GWO-inspired repair search. |

## 4. Metaheuristic rescheduling execution

The main optimizer execution path is:

```text
Synthetic DAG workflow
          |
          v
Heterogeneous VM configuration
          |
          v
Initial HEFT-inspired scheduling
          |
          v
VM failure event
          |
          v
Disruption impact analysis
          |
          v
Identification of completed and affected tasks
          |
          v
Selective repair problem construction
          |
          v
GA / GWO-inspired optimization
          |
          v
Candidate schedule evaluation
          |
          v
Repaired workflow schedule
```

The initial schedule is generated using a HEFT-inspired list scheduling approach. When a failure is sampled, the framework identifies unfinished tasks assigned to the failed VM and their unfinished descendants.

Completed tasks retain their original execution timings. The remaining repair tasks are decoded while considering workflow dependencies, VM availability, and existing task intervals.

The schedule decoder searches for the earliest feasible idle interval on a VM instead of automatically placing every new task after its latest scheduled task.

## 5. Optimization approaches

### Genetic Algorithm (GA)

The GA-based repair approach represents a candidate solution using:

- Task execution priority order.
- VM assignment for each repair task.

The implementation uses population-based candidate generation, selection, crossover, mutation, and candidate evaluation.

### Grey Wolf Optimizer (GWO)-inspired approach

The GWO implementation uses a discrete leader-guided search strategy. It updates VM assignments using selected leaders and modifies task priority orders during the search.

The current implementation is a simplified discrete GWO-inspired adaptation. It should not be described as a direct implementation of the canonical continuous GWO equations.

## 6. Discrete-event simulation

The separate discrete-event simulator is implemented in `earm/discrete_event.py`.

It uses Python's built-in `heapq` priority queue to process workflow execution events.

Current capabilities include:

- DAG task readiness and precedence constraints.
- Heterogeneous VM execution speeds.
- Task-start and task-completion events.
- Permanent VM failure events.
- Interruption of a running task.
- Restart of interrupted work from the beginning.
- Lost execution-time calculation.
- Event and task execution logs.

The discrete-event simulator currently models execution and failure handling independently of the GA/GWO repair optimizer. Integration of event-triggered metaheuristic repair is a subsequent development step.

## 7. Installation and requirements

Clone or download the repository:

```bash
git clone https://github.com/Mohammad-Qasim3/EARM.git
cd EARM
```

Create and activate a virtual environment:

**Windows**

```bash
python -m venv .venv
.venv\Scripts\activate
```

**Linux/macOS**

```bash
python -m venv .venv
source .venv/bin/activate
```

Install the required Python packages:

```bash
pip install -r requirements.txt
```

The current requirements include:

- NumPy
- PyTorch
- Matplotlib
- Pandas
- Pytest

## 8. Running the framework

### Run GA/GWO-based rescheduling

Execute:

```bash
python main.py
```

Alternatively, open `main.py` in Python IDLE and press **F5**.

The script creates a synthetic workflow, generates an initial schedule, and runs the GA and GWO-inspired repair approaches using the configured seed.

### Run discrete-event simulation

Configure the experiment in `config.py`:

```python
EXPERIMENT = "E2"  # E1, E2, or E3
```

The available experiment configurations are:

| Experiment | Description |
|---|---|
| E1 | Baseline execution without a VM failure. |
| E2 | Execution with a VM failure at the configured failure time. |
| E3 | Execution with a VM failure at the configured failure time, allowing a different failure scenario to be specified. |

The failure VM and failure time are configured using:

```python
FAILURE_VM_ID = 0
FAILURE_TIME = 4.9374449177544015
```

Run the simulation:

```bash
python run_discrete_event.py
```

Alternatively, open `run_discrete_event.py` in Python IDLE and press **F5**.

The output includes the experiment configuration, initial HEFT makespan, failure information, completed and interrupted tasks, restart count, lost execution time, workflow makespan, and execution-event logs.

## 9. Configuration

The main experiment parameters are defined in `config.py`.

```python
SEED = 7
NUM_TASKS = 30
NUM_VMS = 6
DEADLINE_FACTOR = 1.25
DISRUPTION_TIME_FRACTION = 0.35

EXPERIMENT = "E2"

FAILURE_VM_ID = 0
FAILURE_TIME = 4.9374449177544015

GA_POPULATION = 20
GA_GENERATIONS = 20
GWO_POPULATION = 20
GWO_ITERATIONS = 20
```

These parameters control workflow size, VM count, deadline configuration, failure scenario, and optimizer settings.

## 10. Testing

Run the available tests from the project root directory:

```bash
python -m pytest -q
```

Tests should be used to check workflow dependencies, schedule feasibility, VM non-overlap, disruption handling, and optimizer behavior as the implementation develops.

## 11. Current limitations and development scope

EARM is a research prototype under development. The following limitations apply to the current implementation:

- The workflow generator currently uses synthetic DAG workflows.
- The initial scheduler is HEFT-inspired and does not include a full communication-cost model.
- The failure model currently focuses on permanent VM failure.
- Interrupted tasks restart from the beginning; checkpoint-based recovery is not implemented.
- The discrete-event simulator and metaheuristic repair path are separate.
- The four-objective scoring interface requires further integration and validation.
- The current GWO implementation is a simplified discrete adaptation.
- DQN modules are a development scaffold; no DQN-based scheduling performance is claimed.
- The framework is a custom research simulator and has not been validated as a replica of CloudSim or WorkflowSim.
- Benchmark trace ingestion, multiple failure events, calibrated failure distributions, and broader experimental validation remain future development tasks.

## 12. Reproducibility

For reproducible experiments, record:

- Random seed.
- Workflow configuration and task dependencies.
- VM configuration and execution capacities.
- Failure time and failed VM.
- GA/GWO population and iteration parameters.
- Objective-function definitions.
- Python and package versions.
- Individual run results and execution logs.

Comparative experiments should use matched workflow and failure scenarios for the algorithms being evaluated.

## 13. Research direction

The ongoing development of EARM focuses on:

1. Completing and validating the four-objective evaluation mechanism.
2. Strengthening selective, dependency-aware schedule repair.
3. Integrating event-driven failure detection with metaheuristic rescheduling.
4. Conducting reproducible multi-seed GA and GWO experiments.
5. Evaluating recovery overhead, schedule instability, makespan, and deadline violation.
6. Extending the framework toward more realistic workflow failure scenarios.

---

**Repository:** https://github.com/Mohammad-Qasim3/EARM

**Framework:** Event-Triggered Adaptive Rescheduling Metaheuristic (EARM)
