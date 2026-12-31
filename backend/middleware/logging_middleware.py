async def log_requests(request, call_next):
    response = await call_next(request)
    return response
