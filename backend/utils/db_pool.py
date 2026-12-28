from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, scoped_session

class DatabasePool:
    def __init__(self, database_url: str, pool_size=5):
        self.engine = create_engine(
            database_url,
            pool_size=pool_size,
            max_overflow=10,
            pool_pre_ping=True
        )
        self.Session = scoped_session(sessionmaker(bind=self.engine))
    
    def get_session(self):
        return self.Session()
