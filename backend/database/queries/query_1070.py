"""Query function 1070 for database operations"""

def query_1070(session):
    """Execute query 1070"""
    try:
        result = session.execute('SELECT 1 as id').fetchall()
        return result
    except Exception as e:
        return []
