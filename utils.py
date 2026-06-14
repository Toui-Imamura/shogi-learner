import random


def softmax(x):
    import math
    e = [math.exp(v) for v in x]
    s = sum(e)
    return [v/s for v in e]


def argmax(x):
    return max(range(len(x)), key=lambda i: x[i])
