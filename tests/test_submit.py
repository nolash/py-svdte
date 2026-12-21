import unittest
import logging
import os

from svdte.registry import DTEValue
from svdte.store import Store, StoreType
from svdte.ctrl import Ctrl
from svdte.entity import SelfEntity
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.config import load_config
from svdte.context import Context
from svdte.submit import Submitter
from svdte.testutil import dte_mock

test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestSubmit(unittest.TestCase):

    def setUp(self):
        self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        self.store = Store(None, typ=StoreType.MEM)
        self.ctrl = Ctrl(self.store)
        self.emitter = SelfEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity, ctrl=self.ctrl)
        self.cfg = load_config(config_path)


    def test_submit_id_store(self):
        ctx = Context(self.emitter, cfg=self.cfg)
        #o = Submitter(ctx, store=self.store)
        o = Submitter(ctx)
        v = dte_mock(ctx)
        r = o.next_submit_id(v)
        r = o.next_submit_id(v)
        self.assertEqual(r, 2)
        
        o = Submitter(ctx)
        v = dte_mock(ctx)
        r = o.next_submit_id(v)
        self.assertEqual(r, 1)

        o = Submitter(ctx, store=self.store)
        v = dte_mock(ctx)
        r = o.next_submit_id(v)
        r = o.next_submit_id(v)
        self.assertEqual(r, 2)

        o = Submitter(ctx, store=self.store)
        v = dte_mock(ctx)
        r = o.next_submit_id(v)
        self.assertEqual(r, 3)

        emitter = SelfEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='1324133', tax_number='1324-132312-131-2', location=self.location, activity=self.activity, ctrl=self.ctrl)
        ctx = Context(emitter, cfg=self.cfg)
        o = Submitter(ctx, store=self.store)
        v = dte_mock(ctx)
        r = o.next_submit_id(v)
        self.assertEqual(r, 1)

        ctx = Context(self.emitter, cfg=self.cfg)
        o = Submitter(ctx, store=self.store)
        v = dte_mock(ctx)
        r = o.next_submit_id(v)
        self.assertEqual(r, 4)


if __name__ == '__main__':


    unittest.main()
