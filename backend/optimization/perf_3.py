class LazyLoader:
    def __init__(self, func): self.func = func
    def load(self): return self.func()
