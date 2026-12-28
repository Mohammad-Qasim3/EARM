from dataclasses import dataclass, field
from typing import Dict, List, Tuple

@dataclass
class Task:
    task_id: int
    length: float
    parents: List[int] = field(default_factory=list)
    deadline: float | None = None

@dataclass
class VM:
    vm_id: int
    mips: float
    available: bool = True
    slowdown: float = 1.0

@dataclass
class TaskTiming:
    task_id: int
    vm_id: int
    start: float
    finish: float

@dataclass
class Schedule:
    timings: Dict[int, TaskTiming] = field(default_factory=dict)

    def makespan(self) -> float:
        return max((x.finish for x in self.timings.values()), default=0.0)

@dataclass
class Disruption:
    time: float
    vm_id: int
    kind: str = "failure"
    slowdown_factor: float = 1.0

@dataclass
class ExecutionSnapshot:
    completed: set[int]
    interrupted: set[int]
    pending: set[int]
    now: float
    failed_vms: set[int]
    actual_finish: Dict[int, float] = field(default_factory=dict)
