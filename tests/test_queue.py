import unittest
import tempfile
import shutil
import logging
import uuid
import os

from svdte.queue import ProcessingQueue, QueueItem
from svdte.dte import DTE
from svdte.entity import TaxEntity, SelfEntity
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.tax import Tax
from svdte.config import load_config
from svdte.ctrl import Ctrl
from svdte.store import Store, StoreType
from svdte.context import Context
from svdte.testutil import dte_mock


test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class MockSigner:

    def sign(self, dte, pw=None):
        return str(uuid.uuid4())


class MockFailSigner:

    def sign(self, dte, pw=None):
        return None


class MockSubmitter:

    def put_signed(self, dte, signed_blob, pw=None, submid_id=0):
        return str(uuid.uuid4())


class MockFailSubmitter:

    def put_signed(self, dte, signed_blob, pw=None, submid_id=0):
        return None


class MockAux:

    def __init__(self, name):
        self.name = name


    def state_name(self):
        return self.name


class MockCallback:

    def __init__(self, label, match_state=None):
        self.count = 0
        self.last_item = None
        self.label = label
        self.match_state = match_state


    def callback(self, item, dte, state_name, extra=None):
        if self.match_state != None:
            if state_name not in self.match_state:
                return True
        self.count += 1
        logg.debug('callback {} - {}: {} {}'.format(self.label, self.count, item, state_name))
        return True


    def __str__(self):
        return self.label


class TestQueue(unittest.TestCase):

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


    def test_queue_new(self):
        signer = MockSigner()
        q = ProcessingQueue(self.cfg, self.store, signer)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        self.store.put_dte(o)

        #item = QueueItem(o)
        #q.new(item)
        item = q.start(o.get_uu())


    def test_queue_custom(self):
        signer = MockSigner()
        foo = MockAux('foo')
        bar = MockAux('bar')
        q = ProcessingQueue(self.cfg, self.store, signer, aux=[foo, bar], trace=True)
        self.assertEqual(q.states.name(4), 'FOO')
       

    def test_queue_callbacks(self):
        ctx = Context(self.emitter, cfg=self.cfg)
        cb_foo = MockCallback('foo')
        cb_bar = MockCallback('bar', match_state=['SUBMIT'])
        #recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = dte_mock(ctx, DTEValue.DOC_CCFE)
        #tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        #v = DTELine(12.123421, 'Very unhealthy food', '42')
        #o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        self.store.put_dte(o)

        signer = MockSigner()
        submitter = MockSubmitter()
        foo = MockAux('foo')
        bar = MockAux('bar')
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter, aux=[foo, bar], trace=True)
        q.add_callback(cb_foo.callback)
        q.add_callback(cb_bar.callback)
        q.start(o.get_uu())
        self.assertEqual(cb_foo.count, 2)
        self.assertEqual(cb_bar.count, 1)


    def test_queue_submit(self):
        signer = MockSigner()
        submitter = MockSubmitter()
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        self.store.put_dte(o)

        #item = QueueItem(o)
        #q.new(item)
        item = q.start(o.get_uu())


    def test_queue_signfail(self):
        signer = MockSigner()
        submitter = MockFailSubmitter()
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        self.store.put_dte(o)

        #item = QueueItem(o)
        #q.new(item)
        item = q.start(o.get_uu())


    def test_queue_submitfail(self):
        signer = MockFailSigner()
        submitter = MockSubmitter()
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        self.store.put_dte(o)

        #item = QueueItem(o)
        #q.new(item)
        item = q.start(o.get_uu())


    def test_queue_resume(self):
        signer = MockFailSigner()
        submitter = MockSubmitter()
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        self.store.put_dte(o)
        uu = o.get_uu()

        #item = QueueItem(o)
        #q.new(item)
        item = q.start(o.get_uu())

        submitter = MockSubmitter()
        signer = MockSigner()
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        q.resume(uu)


if __name__ == '__main__':
    unittest.main()
