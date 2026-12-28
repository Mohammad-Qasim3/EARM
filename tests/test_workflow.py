from earm.workflow import Workflow

def test_synthetic_workflow_is_acyclic():
    wf = Workflow.synthetic(30, seed=2)
    assert len(wf.topological_order) == 30
