from sqlalchemy import Column, Integer, String, DateTime
class Session:
    id = Column(Integer, primary_key=True)
    user_id = Column(Integer)
    created_at = Column(DateTime)
