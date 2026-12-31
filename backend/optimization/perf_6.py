def compress_response(data):
    import gzip
    return gzip.compress(data.encode())
