import os


def uncompress_ctrl(s):
    return 'DTE-{}-{}-{}'.format(s[:2], s[2:10], s[10:])


def to_imprtname(uu, tax_number, ctrl, ext):
    return '{}-{}-{}.{}'.format(uu, tax_number, trl, ext)


def from_imprtname(s):
    (v, ext) = os.path.splitext(s)
    o = v.split('-')
    try:
        uu = '{}-{}-{}-{}-{}'.format(o[0], o[1], o[2], o[3], o[4])
    except IndexError:
        return None
    tax = None
    ctrl = None
    try:
        tax = o[5]
        ctrl = uncompress_ctrl(o[6])
    except IndexError as e:
        pass
    return (uu, tax, ctrl,)
