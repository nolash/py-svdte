import enum


def ident_deserialize(o):
    return None


class IdentType(enum.Enum):
    """!Defines forms of identitication documents to associate with an entity.

    Corresponds to \ref svdte::dte::registry::DTEValue "svdte.dte.DTEValue" of type \ref svdte::dte::registry::DTECat "svdte.dte:DTECat.IDENT".

    The enumeration keys are mapped to values from `CAT-022` in *Catálogos Facturicación Electrónica*.
    """
    CITIZEN = 'IDENT_CITIZEN'
    RESIDENT = 'IDENT_RESIDENT'
    PASSPORT = 'IDENT_PASSPORT'
    OTHER = 'IDENT_OTHER'


class Ident:
    """!Instantiate an identification source to be used with an entity.

    @param typ Type of documentation source as \ref svdte::ident::IdentType.
    @param value The unique value on the documentation source (e.g. passport number).
    """
    def __init__(self, typ, value):
        self.validate(typ, value)
        self.typ = typ
        self.value = value
        self.desc = None


    def validate(self, k, v):
        """!Validate all values set on the entity.

        @return Whether or not valid.
        @todo Currently a no-op, always returns True.
        """
        return True


    def get_typ(self):
        """!Return the type of identity item.
        """
        return self.typ


    def get_value(self):
        """!Return the identifier value of the identity item.
        """
        return self.value


def ident_from_config(cfg):
    """!Instantiate an identification object from a configuation object.

    @param cfg Configuration to read from, of type \ref svdte::config:Cfg.
    @return `Ident` or `None`.
    """
    s = cfg.get('IDENT_TYP')
    if s == None:
        return None
    ident_typ = getattr(IdentType, s.upper())
    ident_uid = cfg.get('IDENT_UID')
    return Ident(ident_typ, ident_uid)
