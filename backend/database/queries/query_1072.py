"""Query function 1072 for database operations"""

def query_1072(session):
    """Execute query 1072"""
    try:
        result = session.execute('SELECT 1 as id').fetchall()
        return result
    except Exception as e:
        return []
