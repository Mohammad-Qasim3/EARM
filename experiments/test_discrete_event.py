from earm.models import Task, Disruption
from earm.workflow import Workflow
from earm.cloud import make_heterogeneous_vms
from earm.schedule import heft_schedule
from earm.discrete_event import DiscreteEventSimulator


def test_event_simulator_completes_workflow_without_failure():
    wf = Workflow([Task(0, 1000), Task(1, 1000, [0]), Task(2, 1000, [0])])
    vms = make_heterogeneous_vms(2)
    plan = heft_schedule(wf, vms)
    result = DiscreteEventSimulator(wf, vms, plan).run()
    assert result["completed_tasks"] == {0, 1, 2}
    assert result["task_start"][1] >= result["task_finish"][0]
    assert result["task_start"][2] >= result["task_finish"][0]


def test_failure_interrupts_and_restarts_running_task():
    wf = Workflow([Task(0, 10000), Task(1, 1000, [0])])
    vms = make_heterogeneous_vms(2)
    plan = heft_schedule(wf, vms)
    # Fail the VM selected for task 0 while task 0 is running.
    failed_vm = plan.timings[0].vm_id
    result = DiscreteEventSimulator(
        wf, vms, plan, [Disruption(time=2.0, vm_id=failed_vm)]
    ).run()
    assert result["completed_tasks"] == {0, 1}
    assert 0 in result["interrupted_tasks"]
    assert result["restart_count"] == 1
    assert failed_vm in result["failed_vms"]


def test_completed_task_is_not_restarted_by_later_failure():
    wf = Workflow([Task(0, 1000), Task(1, 1000, [0])])
    vms = make_heterogeneous_vms(2)
    plan = heft_schedule(wf, vms)
    failed_vm = plan.timings[0].vm_id
    # Task 0 takes less than 2 simulated time units on the selected VM.
    result = DiscreteEventSimulator(
        wf, vms, plan, [Disruption(time=2.0, vm_id=failed_vm)]
    ).run()
    assert 0 in result["completed_tasks"]
    assert 0 not in result["interrupted_tasks"]
