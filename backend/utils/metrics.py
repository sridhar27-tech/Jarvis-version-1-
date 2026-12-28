from datetime import datetime
from collections import defaultdict

class MetricsCollector:
    def __init__(self):
        self.metrics = defaultdict(list)
    
    def record(self, metric_name: str, value: float):
        self.metrics[metric_name].append({
            'value': value,
            'timestamp': datetime.utcnow()
        })
    
    def get_average(self, metric_name: str) -> float:
        values = [m['value'] for m in self.metrics.get(metric_name, [])]
        return sum(values) / len(values) if values else 0.0
