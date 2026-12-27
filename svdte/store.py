"""!State store for DTE emitter and imports.

The store gives the client a lot of freedom. For example, it's easy to overwrite existing records. No consistency between semantic key and document value is checked, outside of what is already provided by export and import functionality.

@todo Coherent definition location of store keys
"""
import enum
import zlib
import logging
import uuid
import os
import io
import uuid
import json

from whee.lmdb import LMDBStore
from whee.fs import FsStore
from whee.mem import MemStore

from svdte.dte import DTE, ctrl_key_from_dte
from svdte.registry import cat_from_value, DTEValue, DTECat
from svdte import version_bytes
from svdte.ctrl import from_ctrl_str, ctrl_key_for
from svdte.entity import entity_to_config, TaxEntity, normalize_phone_number

logg = logging.getLogger('store')


class StoreKey(enum.Enum):
    """!Key prefix dictionaries for types in the key-value store.
    """

    ## Key-value store version information.
    VERSION = b'\x00'
    ## Serialized entity, keyed by arbitrary uuid
    ENTITY = b'\x01'
    ## Serialized DTE, by entity and "Código de Generación".
    DTE = b'\x02'
    ## Per-entity location and env "Número de Contról" serial number state.
    CTRL = b'\x03'
    ## API "submission id" serial number state, per entity location and env.
    SUBMIT = b'\x04'
    ### Queue entries (to be integrated, now there are two different stores)
    #QUEUE = b'\x10'
    ## Entity by NRC
    ENTITYNRC = b'\x20'
    ## Entity by NIT
    ENTITYNIT = b'\x21'
    ## Entity by phone
    ENTITYPHONE = b'\x22'
    ## Entity by phone
    ENTITYEMAIL = b'\x23'
    ## Entity by label
    ENTITYLABEL = b'\x24'
    ## Unused
    DTESRCSELF = b'\x30'
    ## Unused
    DTESRCRCPT = b'\x31'
    ## Custom DTE data
    DTECUSTOM = b'\xf0'
    ## Custom entity data
    ENTITYCUSTOM = b'\xf1'
    

class StoreType(enum.IntEnum):
    """!Control what type of store backend to use.
    """

    ## In-memory backend
    MEM = 0
    ## Hex filename based filesystem backend.
    FS = 1
    ## LMDB backend
    LMDB = 2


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
            location = os.path.realpath(location)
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


    def put_entity(self, entity, exist_ok=False):
        """!Add an entity to the store.
        """
        k_nrc = None
        k = None
        phone = entity.get_phone()
        k_phone = None
        if phone != None:
            k_phone = normalize_phone_number(phone)
        if isinstance(entity, TaxEntity):
            nrc = entity.get_registry_number()
            nrc = int(nrc)
            k_nrc = StoreKey.ENTITYNRC.value + nrc.to_bytes(3, byteorder='big')
            k = k_nrc
        elif phone != None:
            k = k_phone

        if k != None: 
            v = None
            try:
                v = self.get(k)
            except FileNotFoundError:
                pass
            if not exist_ok and v != None:
                raise FileExistsError(nrc)

        uu = uuid.uuid4()
        w = io.StringIO()
        entity_to_config(entity, w=w)
        s = w.getvalue()
        b = zlib.compress(s.encode('utf-8'), level=zlib.Z_BEST_COMPRESSION)
        k = StoreKey.ENTITY.value + uu.bytes
        self.put(k, b, exist_ok=exist_ok)
     
        v = uu.bytes
        if isinstance(entity, TaxEntity):
            k = k_nrc
            self.put(k, v, exist_ok=exist_ok)
            nit = entity.get_tax_number()
            nit = int(nit)
            k = StoreKey.ENTITYNIT.value + nit.to_bytes(6, byteorder='big')
            self.put(k, v, exist_ok=exist_ok)
       
        if k_phone != None:
            k = StoreKey.ENTITYPHONE.value + k_phone.encode('ascii')
            self.put(k, v, exist_ok=exist_ok)

        k = entity.get_email()
        if k != None:
            k = StoreKey.ENTITYEMAIL.value + k.encode('ascii')
            self.put(k, v, exist_ok=exist_ok)

        k = entity.get_label()
        if k != None:
            o = {'label':k}
            k = StoreKey.ENTITYLABEL.value + k.encode('utf-8')
            self.put(k, v, exist_ok=exist_ok)
            v = json.dumps(o)
            v = zlib.compress(v.encode('utf-8'), level=zlib.Z_BEST_COMPRESSION)
            k = uu.bytes
            self.put(k, v, exist_ok=exist_ok)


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
