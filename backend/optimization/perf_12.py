def memoize(func):
    cache = {}
    def wrapper(*args): return func(*args)
    return wrapper
