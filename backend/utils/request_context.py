from contextvars import ContextVar
from typing import Optional

request_context: ContextVar[Optional[dict]] = ContextVar('request_context', default=None)

class RequestContext:
    def __init__(self, user_id: str, session_id: str):
        self.user_id = user_id
        self.session_id = session_id
        self.metadata = {}
    
    @classmethod
    def get_current(cls) -> Optional['RequestContext']:
        return request_context.get()
    
    @classmethod
    def set_current(cls, context: 'RequestContext'):
        request_context.set(context)
