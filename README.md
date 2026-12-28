# EARM: Event-triggered Adaptive Rescheduling Metaheuristic

This is the first runnable Python prototype of EARM. It provides:
- DAG workflow generation and validation
- heterogeneous VM model
- HEFT-style initial scheduling
- deterministic schedule decoding with precedence constraints
- disruption impact analysis and selective repair
- simple GA and GWO search operators
- three-objective evaluation and a Pareto archive
- a DQN implementation scaffold for offline training

## Setup

```bash
python -m venv .venv
# Windows:
.venv\Scripts\activate
# macOS/Linux:
source .venv/bin/activate

pip install -r requirements.txt
python main.py
```

## Important scope note

This prototype uses a transparent restart-from-zero policy for interrupted tasks.
It is a research simulator, not a production cloud simulator. The initial version
uses one injected disruption per episode. Multiple-event simulation, calibrated
failure distributions, benchmark trace ingestion, and WorkflowSim validation are
subsequent research milestones.

## Reproducibility

Set the seed in `config.py`. Every experiment should record the seed, workflow,
VM configuration, disruption event, algorithm parameters, and software versions.

## Current execution path

`main.py` creates a synthetic DAG, schedules it, injects one VM failure,
identifies affected unfinished tasks, compares GA/GWO repair candidates, and
prints makespan/recovery/deadline metrics.

The DQN modules are provided as the next integration layer; do not claim DQN
performance until the offline training and held-out evaluation pipeline has
been completed.

## Discrete-event simulator (Milestone 1)

The first execution-based simulator is implemented in `earm/discrete_event.py`.
It uses Python's built-in `heapq` event queue and supports:

- DAG task readiness (a task starts only after all parents complete)
- heterogeneous VM execution speeds
- task start and completion events
- permanent VM failure events
- interruption and restart-from-beginning of a running task
- event and execution logs, including lost execution time

To run it from Python IDLE, open `run_discrete_event.py` and press F5.
This milestone is a custom research simulator, not a replacement or validated
replica of CloudSim/WorkflowSim. It does not yet implement temporary VM recovery,
performance degradation, migration, GA/GWO repair, or DQN decisions.

Run the tests from a terminal opened in the project folder with:

```bash
python -m pytest -q
```
