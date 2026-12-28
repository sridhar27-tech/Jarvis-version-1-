from queue import Queue
from threading import Thread
from typing import Callable

class TaskQueue:
    def __init__(self, num_workers=4):
        self.queue = Queue()
        self.workers = []
        for _ in range(num_workers):
            worker = Thread(target=self._worker)
            worker.daemon = True
            worker.start()
            self.workers.append(worker)
    
    def _worker(self):
        while True:
            func, args, kwargs = self.queue.get()
            try:
                func(*args, **kwargs)
            except Exception as e:
                print(f'Task failed: {e}')
            finally:
                self.queue.task_done()
    
    def enqueue(self, func: Callable, *args, **kwargs):
        self.queue.put((func, args, kwargs))
