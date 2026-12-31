class AsyncQueue:
    def __init__(self): self.queue = []
    async def put(self, item): self.queue.append(item)
