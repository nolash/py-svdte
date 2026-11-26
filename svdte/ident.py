import enum


class IdentType(enum.Enum):
    """Defines forms of identitication documents to associate with an entity.

    Corresponds to :py:enum:`svdte.dte.DTEValue` of type :py:enum:`svdte.dte:DTECat.IDENT`.

    The enumeration keys are mapped to values from `CAT-022` in *Catálogos Facturicación Electrónica*.

    """
    CITIZEN = 'IDENT_CITIZEN'
    RESIDENT = 'IDENT_RESIDENT'
    PASSPORT = 'IDENT_PASSPORT'
    OTHER = 'IDENT_OTHER'


class Ident:
    """Instantiate an identification source to be used with an entity.

    :param typ: Type of documentation source.
    :type typ: :py:enum:`svdte.ident.IdentType`
    :param value: The unique value on the documentation source (e.g. passport number).
    :type value: str

    """
    def __init__(self, typ, value):
        self.validate(typ, value)
        self.typ = typ
        self.value = value
        self.desc = None


    def validate(self, k, v):
        """Validate all values set on the entity.

        :return: Whether or not valid.
        :rtype: boolean

        .. todo::
            Currently a no-op, always returns True.

        """
        return True


    def get_typ(self):
        return self.typ


    def get_value(self):
        return self.value


def ident_from_config(cfg):
    """Instantiate an identification object from a configuation object.

    :param cfg: Configuration to read from.
    :type cfg: :py:class:`svdte.config.Cfg`
    :return: Identification or nothing.
    :rtype: None or :py:class:`svdte.ident.Ident`

    """
    s = cfg.get('IDENT_TYP')
    if s == None:
        return None
    ident_typ = getattr(IdentType, s.upper())
    ident_uid = cfg.get('IDENT_UID')
    return Ident(ident_typ, ident_uid)
