import random
seed = int(input())
rng = random.Random(seed)
a, b = rng.randint(-1000, 1000), rng.randint(-1000, 1000)
print(a, b)
