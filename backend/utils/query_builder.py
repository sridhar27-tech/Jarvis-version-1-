from typing import Dict, List, Any

class QueryBuilder:
    def __init__(self, table_name: str):
        self.table_name = table_name
        self.conditions = []
        self.order_by_clause = None
        self.limit_value = None
    
    def where(self, field: str, operator: str, value: Any):
        self.conditions.append(f"{field} {operator} '{value}'")
        return self
    
    def order_by(self, field: str, direction='ASC'):
        self.order_by_clause = f"ORDER BY {field} {direction}"
        return self
    
    def limit(self, count: int):
        self.limit_value = f"LIMIT {count}"
        return self
    
    def build(self) -> str:
        query = f"SELECT * FROM {self.table_name}"
        if self.conditions:
            query += " WHERE " + " AND ".join(self.conditions)
        if self.order_by_clause:
            query += f" {self.order_by_clause}"
        if self.limit_value:
            query += f" {self.limit_value}"
        return query
