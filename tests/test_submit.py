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
#from svdte.submit import Submitter
from svdte.testutil import emit_mock, dte_mock, MockSubmitter, SVDTETestGenerate

test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestSubmit(SVDTETestGenerate, unittest.TestCase):

    def test_submit_id_store(self):
#        ctx = Context(self.emitter, cfg=self.cfg)
        #o = Submitter(ctx, store=self.store)
        o = MockSubmitter(self.ctx)
        v = dte_mock(self.ctx)
        r = o.next_submit_id(v)
        r = o.next_submit_id(v)
        self.assertEqual(r, 2)
        
        o = MockSubmitter(self.ctx)
        v = dte_mock(self.ctx)
        r = o.next_submit_id(v)
        self.assertEqual(r, 1)

        o = MockSubmitter(self.ctx, store=self.store)
        v = dte_mock(self.ctx)
        r = o.next_submit_id(v)
        r = o.next_submit_id(v)
        self.assertEqual(r, 2)

        o = MockSubmitter(self.ctx, store=self.store)
        v = dte_mock(self.ctx)
        r = o.next_submit_id(v)
        self.assertEqual(r, 3)

        #emitter = SelfEntity(
        #        name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='1324133', tax_number='1324-132312-131-2', location=self.location, activity=self.activity, ctrl=self.ctrl)
        emitter = emit_mock(store=self.store)
        ctx = Context(emitter, cfg=self.cfg)
        o = MockSubmitter(ctx, store=self.store)
        v = dte_mock(ctx)
        r = o.next_submit_id(v)
        self.assertEqual(r, 1)

        ctx = Context(self.emitter, cfg=self.cfg)
        o = MockSubmitter(ctx, store=self.store)
        v = dte_mock(ctx)
        r = o.next_submit_id(v)
        self.assertEqual(r, 4)


if __name__ == '__main__':


    unittest.main()
