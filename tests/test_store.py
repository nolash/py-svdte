import unittest
import tempfile
import logging
import shutil
import uuid
import os

#from svdte.store import dtetyp_key, dte_key, Store
#from svdte.store import dte_key, Store
from svdte.store import dte_key_for, Store
from svdte.registry import DTEValue
from svdte.testutil import dte_mock
from svdte.entity import TaxEntity, SelfEntity
from svdte.ctrl import Ctrl
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.store import Store, StoreType
from svdte.context import Context
from svdte.config import load_config

test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestExporter():

    def export(self):
        return "foobar"


class TestDb(unittest.TestCase):

    def setUp(self):
        self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        store = Store(None, typ=StoreType.MEM)
        ctrl = Ctrl(store)
        self.emitter = SelfEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity, ctrl=ctrl)
        self.queue_path = tempfile.mkdtemp()
        self.cfg = load_config(config_path)
        self.cfg.add(self.queue_path, 'QUEUE_BASE', exists_ok=True)
        self.store = Store(None, typ=StoreType.MEM)


    def tearDown(self):
        shutil.rmtree(self.queue_path)


    def test_makekey(self):
        ctx = Context(self.emitter, cfg=self.cfg)
        o = dte_mock(ctx)
        logg.debug('test ser {}'.format(o.export()))
        
        #v = dtetyp_key(DTEValue.DOC_FE, b'\x03\x04')
        v = dte_key_for(o)
        #self.assertEqual(v, b'\x02\x03\x04')
#        v = dtetyp_key(DTEValue.DOC_FE, b'\x03\x04')
#        self.assertEqual(v, b'\x03\x01\x03\x04')
#        with self.assertRaises(ValueError):
#            v = dtetyp_key(DTEValue.ENV_TEST, b'\x03\x04')


    def test_store(self):
        k = b'\x01\x02'
        v = b'\x03\x04'
        self.store.put(k, v)
        r = self.store.get(k)
        self.assertEqual(r, v)


if __name__ == '__main__':
    unittest.main()
