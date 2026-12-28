from typing import List, Dict, Any

class Paginator:
    def __init__(self, items: List[Any], page: int = 1, per_page: int = 10):
        self.items = items
        self.page = page
        self.per_page = per_page
        self.total = len(items)
    
    def get_page_data(self) -> Dict:
        start = (self.page - 1) * self.per_page
        end = start + self.per_page
        
        return {
            'items': self.items[start:end],
            'page': self.page,
            'per_page': self.per_page,
            'total': self.total,
            'pages': (self.total + self.per_page - 1) // self.per_page
        }
