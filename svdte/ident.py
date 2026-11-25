import enum


class IdentType(enum.Enum):
    CITIZENCARD = 'IDENT_CITIZEN'
    RESIDENTCARD = 'IDENT_RESIDENT'
    PASSPORT = 'IDENT_PASSPORT'
    UNKNOWN = 'IDENT_OTHER'


class Ident:

    def __init__(self, typ, value):
        self.validate(typ, value)
        self.typ = typ
        self.value = value
        self.desc = None


    def validate(self, k, v):
        # raise ValueError if not valid
        return True


def ident_from_config(cfg):
    s = cfg.get('IDENT_TYP')
    if s == None:
        return None
    ident_typ = getattr(IdentType, s.upper())
    ident_uid = cfg.get('IDENT_UID')
    return Ident(ident_typ, ident_uid)
