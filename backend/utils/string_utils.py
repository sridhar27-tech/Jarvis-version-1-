def truncate(text, length):
    return text[:length] + '...' if len(text) > length else text
