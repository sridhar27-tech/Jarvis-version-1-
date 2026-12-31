async def catch_errors(request, call_next):
    try:
        return await call_next(request)
    except:
        return {'error': 'Internal error'}
