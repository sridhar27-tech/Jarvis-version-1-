from typing import List, Callable, Any
from concurrent.futures import ThreadPoolExecutor, as_completed

class BatchProcessor:
    def __init__(self, batch_size: int = 100, max_workers: int = 4):
        self.batch_size = batch_size
        self.max_workers = max_workers
    
    def process(self, items: List[Any], processor: Callable) -> List[Any]:
        results = []
        with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
            futures = []
            for i in range(0, len(items), self.batch_size):
                batch = items[i:i + self.batch_size]
                future = executor.submit(self._process_batch, batch, processor)
                futures.append(future)
            
            for future in as_completed(futures):
                results.extend(future.result())
        
        return results
    
    def _process_batch(self, batch: List[Any], processor: Callable) -> List[Any]:
        return [processor(item) for item in batch]
