from .common import dominates

class ParetoArchive:
    def __init__(self):
        self.items = []
    def add(self, objectives, solution):
        if any(dominates(x[0], objectives) for x in self.items):
            return
        self.items = [x for x in self.items if not dominates(objectives, x[0])]
        self.items.append((tuple(objectives), solution))
    def __len__(self):
        return len(self.items)
