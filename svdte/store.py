import enum
import zlib
import logging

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


class StoreType(enum.IntEnum):
    MEM = 0
    FS = 1
    LMDB = 2


def dtetyp_key(typ, k):
    if cat_from_value(typ) != DTECat.DOC:
        raise ValueError('not a DTE doc type')
    v = int(typ.value[1])
    k = StoreKey.DTE.value + v.to_bytes(1) + k
    return k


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


    def put(self, k, v):
        self.db.put(k, v)
        self.db.flush()


    def put_dte(self, typ, k, v):
        k = dtetyp_key(typ, k)
        s = v.export()
        b = zlib.compress(s.encode('utf-8'), level=zlib.Z_BEST_COMPRESSION)
        return self.put(k, b)


    def put_dte_instance(self, dte):
        v = dte.get_uu_bytes()
        k = dtetyp_key(dte.get_type(), v)
        s = dte.export_finalized()
        b = zlib.compress(s.encode('utf-8'), level=zlib.Z_BEST_COMPRESSION)
        return self.put(k, b)


    def get(self, k):
        v = self.db.get(k)
        return v


    def get_dte(self, typ, k):
        k = dtetyp_key(typ, k)
        v = self.db.get(k)
        b = zlib.decompress(v)
        return b.decode('utf-8')


    def close(self):
        self.db.stop()
        self.db.close()
