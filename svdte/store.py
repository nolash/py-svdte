"""!State store for DTE emitter and imports.

The store gives the client a lot of freedom. For example, it's easy to overwrite existing records. No consistency between semantic key and document value is checked, outside of what is already provided by export and import functionality.
"""
import enum
import zlib
import logging
import uuid

from whee.lmdb import LMDBStore
from whee.fs import FsStore
from whee.mem import MemStore

from svdte.dte import DTE, ctrl_key_from_dte
from svdte.registry import cat_from_value, DTEValue, DTECat
from svdte import version_bytes
from svdte.ctrl import from_ctrl_str, ctrl_key_for

logg = logging.getLogger('store')


class StoreKey(enum.Enum):
    """!Key prefix dictionaries for types in the key-value store.
    """

    ## Key-value store version information.
    VERSION = b'\x00'
    ## Serialized entity
    ENTITY = b'\x01'
    ## Serialized DTE, by entity and "Código de Generación".
    DTE = b'\x02'
    ## Unused
#    DTETYP = b'\x03'
## Per-entity location and env "Número de Contról" serial number state.
    CTRL = b'\x03'
    ## API "submission id" serial number state, per entity location and env.
    SUBMIT = b'\x04'
    ## Unused
    DTESRCSELF = b'x\10'
    ## Unused
    DTESRCRCPT = b'x\11'
    ## Unused
    DTESRCSIG = b'x\12'
    

class StoreType(enum.IntEnum):
    """!Control what type of store backend to use.
    """

    ## In-memory backend
    MEM = 0
    ## Hex filename based filesystem backend.
    FS = 1
    ## LMDB backend
    LMDB = 2


#def dtetyp_key(typ, k):
#    """!Generate a document type based key.
#
#    @param typ Document type, as `svdte.registry.DTEValue` of type `svdte.registry.DTECat`.
#    @param k Código de Generación as bytes.
#    @exception ValueError Invalid parameter value.
#    @return Generated key bytes.
#    @todo Unused, perhaps not even useful.
#    """
#    if cat_from_value(typ) != DTECat.DOC:
#        raise ValueError('not a DTE doc type')
#    v = int(typ.value[1])
#    k = StoreKey.DTETYP.value + v.to_bytes(1) + k
#    return k
#

#def dte_key(k):
#    """!Generate a naïve DTE asset based key.
#
#    @param k Código de Generación as bytes.
#    @return Generated key bytes.
#    """
#    return StoreKey.DTE.value + k


def dte_key_for(dte):
    k = dte.get_uu_bytes()
    k = ctrl_key_from_dte(dte) + k
    return StoreKey.DTE.value + k


def dte_key_from_parts(uu, ctrl, env=DTEValue.ENV_TEST):
    if isinstance(uu, str):
        uu = uuid.UUID(uu)
    elif isinstance(uu, bytes):
        uu = uuid.UUID(bytes=uu)
    uu = uu.bytes
    v = ctrl
    if isinstance(v, str):
        v = from_ctrl_str(v)
    ctrl = ctrl_key_for(v[0], v[1], v[2], v[3], year=v[5], env=env)
    return StoreKey.DTE.value + ctrl + uu


def dte_key_parts(k):
    pfx = k[0]
    v = from_ctrl_key(k[1:10])
    ctrl = to_ctrl_str(v[0], v[1], v[2], v[3], 0, year=v[4])
    uu = uuid.UUID(k[10:])
    return (uu, ctrl, v[5],)


class Store:
    """!Store backend abstraction over the `whee` interface providing some facilitator functions for handling svdte objects.

    Incompatible store versions must be migrated manually.

    @param location Where to connect to store. Format and significance depends on backend.
    @param typ `StoreType` value defining which backend to create store from.
    @exception RuntimeError existing store version is not compatible with current application version.
    @exception FileNotFoundError general store error.
    @see `whee`
    """

    ## Name prefix to use for database storage. Actual practical usage depends on backend.
    dbname = 'svdte'

    def __init__(self, location, typ=StoreType.FS):
        self.db = None
        if typ == StoreType.MEM:
            self.db = MemStore()
        elif typ == StoreType.FS:
            self.db = FsStore(base=location, dbname=self.dbname)
        elif typ == StoreType.LMDB:
            self.db = LMDBStore(base=location, dbname=self.dbname)
        self.check_version()


    def __del__(self):
        try:
            self.db.close()
        except AttributeError:
            pass


    def check_version(self):
        """!Verify version is compatible with current application, and apply current application version on mismatch.

        @exception FileNotFoundError key not found in database
        """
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
        """!Put a single arbitrary key-value pair atomically.

        @param k Key, bytes.
        @param v Value, bytes.
        @param exist_ok Overwrite value if key exists.
        @see `whee.Interface.put`
        """
        self.db.put(k, v, exist_ok=exist_ok)
        self.db.flush()
        return k


#    def put_dte_typ(self, typ, k, v, exist_ok=False):
#        """!Put a
#
#        Put 
#        """
#        uu = uuid.UUID(k)
#        k = dtetyp_key(typ, uu.bytes)
#        s = v.export()
#        b = zlib.compress(s.encode('utf-8'), level=zlib.Z_BEST_COMPRESSION)
#        return self.put(k, b, exist_ok=exist_ok)
#

    def put_dte(self, dte, exist_ok=False):
        """!Add DTE document to the store.
    
        @param dte A `svdte.dte.DTE`.
        @param exist_ok If true, overwrites existing DTE record.
        """
        #v = dte.get_uu_bytes()
        k = dte_key_for(dte)
        s = dte.export_finalized()
        b = zlib.compress(s.encode('utf-8'), level=zlib.Z_BEST_COMPRESSION)
        return self.put(k, b, exist_ok=exist_ok)


    def get(self, k):
        """!Get an single arbitrary key-value pair atomically.
       
        @param k Key to retrieve value for, bytes.
        @return Retrieved value as bytes.
        """
        v = self.db.get(k)
        return v


    def get_dte(self, k):
        """!Get a DTE document from the store.

        @param k Key to retrieve DTE for.
        @return `svdte.dte.DTE` instantiated from DTE document data in store, if found.
        @see `svdte.dte.DTE.imprt`
        """
        #uu = uuid.UUID(k)
        #k = dte_key(uu.bytes)
        v = self.db.get(k)
        b = zlib.decompress(v)
        s = b.decode('utf-8')
        return DTE.imprt(s)


    def close(self):
        """!Securely terminate connection, finishing all remaining writes.
        """
        self.db.stop()
        self.db.close()
