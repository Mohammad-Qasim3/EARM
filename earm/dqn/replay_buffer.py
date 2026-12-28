from collections import deque
import random

class ReplayBuffer:
    def __init__(self, capacity=10000):
        self.data = deque(maxlen=capacity)
    def add(self, transition):
        self.data.append(transition)
    def sample(self, batch_size):
        return random.sample(self.data, batch_size)
    def __len__(self):
        return len(self.data)
