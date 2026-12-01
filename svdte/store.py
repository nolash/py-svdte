import enum
import zlib

import lmdb

from svdte.dte import DTEValue, DTECat
from svdte.registry import cat_from_value
from svdte import version_bytes


class StoreKey(enum.Enum):
    VERSION = b'\x00'
    ENTITY = b'\x01'
    DTE = b'\x02'


def dtetyp_key(typ, k):
    if cat_from_value(typ) != DTECat.DOC:
        raise ValueError('not a DTE doc type')
    v = int(typ.value[1])
    k = StoreKey.DTE.value + v.to_bytes(1) + k
    return k


class Store:

    def __init__(self, path):
        self.db = lmdb.open(path)
        self.check_version()


    def __del__(self):
        self.db.close()


    def check_version(self):
        tx = self.db.begin(write=True)
        v = tx.get(StoreKey.VERSION.value)
        if v == None:
            tx.put(StoreKey.VERSION.value, version_bytes())
        tx.commit()


    def put(self, k, v):
        tx = self.db.begin(write=True)
        tx.put(k, v)
        tx.commit()


    def put_dte(self, typ, k, v):
        k = dtetyp_key(typ, k)
        s = v.export()
        b = zlib.compress(s, level=zlib.Z_BEST_COMPRESSION)
        return self.put(k, b)


    def get(self, k):
        tx = self.db.begin()
        v = tx.get(k)
        return v


    def get_dte(self, typ, k):
        k = dtetyp_key(typ, k)
        tx = self.db.begin()
        v = tx.get(k)
        s = zlib.decompress(v)
        return s
