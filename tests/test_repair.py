from earm.workflow import Workflow
from earm.cloud import make_heterogeneous_vms
from earm.schedule import heft_schedule
from earm.events import sample_failure
from earm.repair import analyse_disruption

def test_affected_tasks_are_unfinished():
    wf = Workflow.synthetic(20, seed=3)
    s = heft_schedule(wf, make_heterogeneous_vms(4))
    event = sample_failure(s, make_heterogeneous_vms(4), .3, 5)
    snapshot, affected = analyse_disruption(wf,s,event)
    assert not (affected & snapshot.completed)
