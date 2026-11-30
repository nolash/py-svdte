VERSION = (0, 1, 2,)

def version_bytes():
    b = b''
    for v in VERSION:
        b += v.to_bytes(3, byteorder='big')
    return b
