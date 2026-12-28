from datetime import datetime

class CharacterAnalytics:
    def __init__(self):
        self.usage_stats = {}
    
    def track_character_usage(self, character: str):
        if character not in self.usage_stats:
            self.usage_stats[character] = {'count': 0, 'last_used': None}
        self.usage_stats[character]['count'] += 1
        self.usage_stats[character]['last_used'] = datetime.utcnow()
    
    def get_most_used(self):
        return max(self.usage_stats.items(), key=lambda x: x[1]['count'])[0]
