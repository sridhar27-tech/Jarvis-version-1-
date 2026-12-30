"""Query function 1062 for database operations"""

def query_1062(session):
    """Execute query 1062"""
    try:
        result = session.execute('SELECT 1 as id').fetchall()
        return result
    except Exception as e:
        return []
