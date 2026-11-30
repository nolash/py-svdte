import enum

from svdte.dte import DTEValue, DTECat
from svdte.dte.registry import cat_from_value


class StoreKey(enum.Enum):
    ENTITY = b'\x01'
    DTE = b'\x02'


def dtetyp_key(typ):
    if cat_from_value(typ) != DTECat.DOC:
        raise ValueError('not a DTE doc type')
    v = int(typ.value[1])
    k = StoreKey.DTE.value + v.to_bytes(1)
    return k
