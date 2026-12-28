import random
from collections import defaultdict, deque
from .models import Task

class Workflow:
    def __init__(self, tasks):
        self.tasks = {t.task_id: t for t in tasks}
        self.children = defaultdict(list)
        for t in tasks:
            for p in t.parents:
                if p not in self.tasks:
                    raise ValueError(f"Unknown parent task {p}")
                self.children[p].append(t.task_id)
        self.topological_order = self._topological_sort()

    def _topological_sort(self):
        indegree = {k: len(v.parents) for k, v in self.tasks.items()}
        q = deque(sorted(k for k, d in indegree.items() if d == 0))
        order = []
        while q:
            u = q.popleft()
            order.append(u)
            for v in self.children[u]:
                indegree[v] -= 1
                if indegree[v] == 0:
                    q.append(v)
        if len(order) != len(self.tasks):
            raise ValueError("Workflow contains a cycle")
        return order

    def descendants(self, roots):
        seen, stack = set(), list(roots)
        while stack:
            u = stack.pop()
            for v in self.children[u]:
                if v not in seen:
                    seen.add(v)
                    stack.append(v)
        return seen

    @classmethod
    def synthetic(cls, n=30, seed=7, max_parents=3):
        rng = random.Random(seed)
        tasks = []
        for i in range(n):
            possible = list(range(i))
            k = rng.randint(0, min(max_parents, len(possible)))
            parents = sorted(rng.sample(possible, k)) if k else []
            tasks.append(Task(i, rng.uniform(500, 5000), parents))
        return cls(tasks)
