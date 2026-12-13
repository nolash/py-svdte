import zoneinfo

from .schema import ValidationType


VERSION = (0, 2, 0,)
VERSION_PHASE = 'alpha'
VERSION_REVISION = 1

def version_bytes():
    b = b''
    for v in VERSION:
        b += v.to_bytes(3, byteorder='big')
    return b


def version_string():
    s = ''
    for v in VERSION:
        if len(s) > 0:
            s += '.'
        s += str(v)
    if VERSION_PHASE:
        s += '-' + VERSION_PHASE
        if VERSION_REVISION:
            s += '.' + str(VERSION_REVISION)
    return s

tz = zoneinfo.ZoneInfo('America/El_Salvador')
