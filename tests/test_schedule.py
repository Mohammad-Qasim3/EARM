from earm.workflow import Workflow
from earm.cloud import make_heterogeneous_vms
from earm.schedule import heft_schedule

def test_heft_schedules_every_task():
    wf = Workflow.synthetic(20, seed=3)
    s = heft_schedule(wf, make_heterogeneous_vms(4))
    assert set(s.timings) == set(wf.tasks)
    for tid, task in wf.tasks.items():
        for p in task.parents:
            assert s.timings[tid].start >= s.timings[p].finish
