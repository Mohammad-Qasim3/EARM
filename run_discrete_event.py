
"""Run configurable EARM discrete-event experiments."""

from config import (
    NUM_TASKS,
    NUM_VMS,
    SEED,
    EXPERIMENT,
    FAILURE_VM_ID,
    FAILURE_TIME,
)

from earm.workflow import Workflow
from earm.cloud import make_heterogeneous_vms
from earm.schedule import heft_schedule
from earm.models import Disruption
from earm.discrete_event import DiscreteEventSimulator


def main():

    # Step 1: Create the same workflow and VMs for every experiment.
    workflow = Workflow.synthetic(NUM_TASKS, seed=SEED)
    vms = make_heterogeneous_vms(NUM_VMS)

    # Step 2: Generate the initial HEFT schedule.
    initial_plan = heft_schedule(workflow, vms)

    # Step 3: Configure the disruption.
    disruptions = []

    if EXPERIMENT == "E1":

        # Baseline: no VM failure.
        failure_time = None
        failed_vm = None

    elif EXPERIMENT in ("E2", "E3"):

        failure_time = FAILURE_TIME

        failed_vm = FAILURE_VM_ID

        # Verify that the selected VM is executing a task
        # at the specified failure time in the initial plan.
        active_tasks = [
            timing
            for timing in initial_plan.timings.values()
            if timing.vm_id == failed_vm
            and timing.start <= failure_time < timing.finish
        ]

        if not active_tasks:
            raise RuntimeError(
                "Selected VM is not executing a task "
                "at the configured failure time."
            )

        disruptions = [
            Disruption(
                time=failure_time,
                vm_id=failed_vm,
                kind="failure"
            )
        ]

    else:
        raise ValueError(
            "Invalid EXPERIMENT. Choose E1, E2, or E3."
        )

    # Step 4: Initialise the discrete-event simulator.
    simulator = DiscreteEventSimulator(
        workflow=workflow,
        vms=vms,
        initial_schedule=initial_plan,
        disruptions=disruptions,
        seed=SEED,
    )

    # Step 5: Execute the simulation.
    result = simulator.run()

    # Step 6: Display the results.
    print("\nEARM DISCRETE-EVENT EXPERIMENT")
    print("-----------------------------------")

    print("Experiment:", EXPERIMENT)
    print("Tasks:", len(workflow.tasks))
    print("VMs:", len(vms))
    print("Initial HEFT makespan:", round(
        initial_plan.makespan(), 4
    ))

    print("Failure time:", failure_time)
    print("Failed VM:", failed_vm)

    print("Completed tasks:", len(
        result["completed_tasks"]
    ))

    print("Interrupted tasks:", sorted(
        result["interrupted_tasks"]
    ))

    print("Restart count:", result["restart_count"])

    print("Lost execution time:", round(
        result["lost_execution_time"], 4
    ))

    print("Workflow makespan:", round(
        result["makespan"], 4
    ))

    print("Events processed:", len(
        result["event_log"]
    ))

    print("\nExecution-log records:")

    for row in result["execution_log"]:
        print(row)


if __name__ == "__main__":
    main()
