"""Query function 1073 for database operations"""

def query_1073(session):
    """Execute query 1073"""
    try:
        result = session.execute('SELECT 1 as id').fetchall()
        return result
    except Exception as e:
        return []
