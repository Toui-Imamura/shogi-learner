import random


class ReplayBuffer:
    def __init__(self, capacity=1000000):
        self.buffer = []
        self.capacity = capacity

    def push(self, item):
        if len(self.buffer) >= self.capacity:
            self.buffer.pop(0)
        self.buffer.append(item)

    def sample(self, n):
        return random.sample(self.buffer, n)

    def __len__(self):
        return len(self.buffer)
