from sqlalchemy import Column, Integer, String
class User:
    id = Column(Integer, primary_key=True)
    username = Column(String(50))
    email = Column(String(100))
