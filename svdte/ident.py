"""!Doxxing of natural persons.
"""
import enum
import logging

from .registry import DTEValue, DTEValueReverse, DTECat

logg = logging.getLogger('ident')


class Ident:
    """!Instantiate an identification source to be used with an entity.

    @param typ Type of documentation source as \ref svdte::ident::IdentType.
    @param value The unique value on the documentation source (e.g. passport number).
    """
    def __init__(self, typ, value):
        self.validate(typ, value)
        self.__typ = typ
        self.__value = value
        self.desc = None


    def validate(self, k, v):
        """!Validate all values set on the entity.

        @return Whether or not valid.
        @todo Currently a no-op, always returns True.
        """
        logg.warning('validation noop')
        return True


    def get_typ(self):
        """!Return the type of identity item.
        """
        return self.__typ


    def get_value(self):
        """!Return the identifier value of the identity item, e.g. passport number.
        """
        return self.__value


def ident_deserialize(o):
    """!Convenience function for deserializing ident from dict parsed from DTE JSON.

    Expects the graph under the `.emisor` or `.receptor` key.

    @param o dict corresponding to DTE JSON.
    @return Instantiated `Ident` object, according to the values in the DTE JSON document.
    """
    k = o.get('tipoDocumento')
    if k == None:
        return None
    s = getattr(DTEValueReverse, DTECat.DOC.name + '_' + k)
    typ = getattr(DTEValue, s.value)
    value = o['numDocumento']
    return Ident(typ, value)


def ident_from_config(cfg):
    """!Instantiate an identification object from a configuation object.

    @param cfg Configuration to read from, of type `svdte::config::Cfg`.
    @return `Ident` if defined in config, or `None` if not.
    """
    s = cfg.get('IDENT_TYP')
    if s == None:
        return None
    ident_typ = getattr(DTEValue, s.upper())
    ident_uid = cfg.get('IDENT_UID')
    return Ident(ident_typ, ident_uid)
