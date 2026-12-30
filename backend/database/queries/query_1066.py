"""Query function 1066 for database operations"""

def query_1066(session):
    """Execute query 1066"""
    try:
        result = session.execute('SELECT 1 as id').fetchall()
        return result
    except Exception as e:
        return []
