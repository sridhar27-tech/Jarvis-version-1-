"""Query function 1060 for database operations"""

def query_1060(session):
    """Execute query 1060"""
    try:
        result = session.execute('SELECT 1 as id').fetchall()
        return result
    except Exception as e:
        return []
