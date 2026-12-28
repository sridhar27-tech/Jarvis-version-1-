import uuid
from datetime import datetime, timedelta
from typing import Dict, Optional

class SessionManager:
    def __init__(self, timeout_minutes=30):
        self.sessions = {}
        self.timeout = timedelta(minutes=timeout_minutes)
    
    def create_session(self) -> str:
        session_id = str(uuid.uuid4())
        self.sessions[session_id] = {
            'created': datetime.utcnow(),
            'last_activity': datetime.utcnow(),
            'data': {}
        }
        return session_id
    
    def get_session(self, session_id: str) -> Optional[Dict]:
        session = self.sessions.get(session_id)
        if session and self._is_valid(session):
            session['last_activity'] = datetime.utcnow()
            return session
        return None
    
    def _is_valid(self, session: Dict) -> bool:
        return datetime.utcnow() - session['last_activity'] < self.timeout
