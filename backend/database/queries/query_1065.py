"""Query function 1065 for database operations"""

def query_1065(session):
    """Execute query 1065"""
    try:
        result = session.execute('SELECT 1 as id').fetchall()
        return result
    except Exception as e:
        return []
