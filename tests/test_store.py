import unittest
import tempfile
import logging
import shutil
import uuid
import os

from svdte.store import dte_key_for, Store
from svdte.registry import DTEValue
from svdte.testutil import dte_mock, entity_mock
from svdte.entity import TaxEntity, SelfEntity
from svdte.ctrl import Ctrl
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.store import Store, StoreType
from svdte.context import Context
from svdte.config import load_config
from svdte.testutil import SVDTETestStore

test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestExporter():

    def export(self):
        return "foobar"


class TestDb(SVDTETestStore, unittest.TestCase):

    def test_makekey(self):
        o = dte_mock(self.ctx)
        logg.debug('test ser {}'.format(o.export()))
        
        v = dte_key_for(o)
       

    def test_store(self):
        k = b'\x01\x02'
        v = b'\x03\x04'
        self.store.put(k, v)
        r = self.store.get(k)
        self.assertEqual(r, v)


    def test_entity(self):
        rcpt = entity_mock(self.ctx, taxer=True)
        self.store.put_entity(rcpt)


if __name__ == '__main__':
    unittest.main()
