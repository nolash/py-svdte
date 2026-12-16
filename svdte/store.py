"""!State store for DTE emitter and imports.
"""
import enum
import zlib
import logging
import uuid

from whee.lmdb import LMDBStore
from whee.fs import FsStore
from whee.mem import MemStore

from svdte.dte import DTE
from svdte.registry import cat_from_value, DTEValue, DTECat
from svdte import version_bytes

logg = logging.getLogger('store')


class StoreKey(enum.Enum):
    VERSION = b'\x00'
    ENTITY = b'\x01'
    DTE = b'\x02'
    DTETYP = b'\x03'
    DTESRCSELF = b'x\04'
    DTESRCRCPT = b'x\05'
    CTRL = b'\x06'


class StoreType(enum.IntEnum):
    MEM = 0
    FS = 1
    LMDB = 2


def dtetyp_key(typ, k):
    if cat_from_value(typ) != DTECat.DOC:
        raise ValueError('not a DTE doc type')
    v = int(typ.value[1])
    k = StoreKey.DTETYP.value + v.to_bytes(1) + k
    return k


def dte_key(k):
    return StoreKey.DTE.value + k


class Store:

    dbname = 'svdte'

    def __init__(self, path, typ=StoreType.FS):
        self.db = None
        if typ == StoreType.MEM:
            self.db = MemStore()
        elif typ == StoreType.FS:
            self.db = FsStore(base=path, dbname=self.dbname)
        elif typ == StoreType.LMDB:
            self.db = LMDBStore(base=path, dbname=self.dbname)
        self.check_version()


    def __del__(self):
        try:
            self.db.close()
        except AttributeError:
            pass


    def check_version(self):
        self.db.start(write=True)
        v = None
        try:
            v = self.db.get(StoreKey.VERSION.value)
        except FileNotFoundError:
            v = version_bytes()
            self.db.put(StoreKey.VERSION.value, v)
        logg.debug('have db version {}'.format(v))
        self.db.stop()


    def put(self, k, v, exist_ok=False):
        self.db.put(k, v, exist_ok=exist_ok)
        self.db.flush()


    def put_dte_typ(self, typ, k, v, exist_ok=False):
        uu = uuid.UUID(k)
        k = dtetyp_key(typ, uu.bytes)
        s = v.export()
        b = zlib.compress(s.encode('utf-8'), level=zlib.Z_BEST_COMPRESSION)
        return self.put(k, b, exist_ok=exist_ok)


    def put_dte(self, dte, exist_ok=False):
        v = dte.get_uu_bytes()
        k = dte_key(v)
        s = dte.export_finalized()
        b = zlib.compress(s.encode('utf-8'), level=zlib.Z_BEST_COMPRESSION)
        return self.put(k, b, exist_ok=exist_ok)


    def get(self, k):
        v = self.db.get(k)
        return v


    def get_dte(self, k):
        uu = uuid.UUID(k)
        k = dte_key(uu.bytes)
        v = self.db.get(k)
        b = zlib.decompress(v)
        s = b.decode('utf-8')
        return DTE.imprt(s)



    def get_dte_typ(self, typ, k):
        uu = uuid.UUID(k)
        k = dtetyp_key(typ, uu.bytes)
        v = self.db.get(k)
        b = zlib.decompress(v)
        return b.decode('utf-8')


    def close(self):
        self.db.stop()
        self.db.close()
