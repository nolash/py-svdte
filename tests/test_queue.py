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


test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class MockSigner:

    def sign(self, dte, pw):
        return str(uuid.uuid4())


class MockFailSigner:

    def sign(self, dte, pw):
        return None


class MockSubmitter:

    def put_signed(self, dte, signed_blob, pw_pk=None, pw_submit=None, submid_id=0):
        return str(uuid.uuid4())


class MockFailSubmitter:

    def put_signed(self, dte, signed_blob, pw_pk=None, pw_submit=None, submid_id=0):
        return None


class TestQueue(unittest.TestCase):

    def setUp(self):
        self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        self.emitter = SelfEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        self.path = tempfile.mkdtemp()
        self.cfg = load_config(config_path)

    
    def tearDown(self):
        #shutil.rmtree(self.path)
        pass


    def test_queue_new(self):
        signer = MockSigner()
        q = ProcessingQueue(self.path, self.cfg, signer)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        o.set(DTEValue.ENV_PROD)
        o.set(DTEValue.MODEL_PRIMARY)
        o.set(DTEValue.TRANSMIT_NORMAL)
        o.set(DTEValue.COND_SETTLED)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)

        item = QueueItem(o)
        q.new(item)


    def test_queue_submit(self):
        signer = MockSigner()
        submitter = MockSubmitter()
        q = ProcessingQueue(self.path, self.cfg, signer, submitter=submitter)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        o.set(DTEValue.ENV_PROD)
        o.set(DTEValue.MODEL_PRIMARY)
        o.set(DTEValue.TRANSMIT_NORMAL)
        o.set(DTEValue.COND_SETTLED)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)

        item = QueueItem(o)
        q.new(item)


    def test_queue_signfail(self):
        signer = MockSigner()
        submitter = MockFailSubmitter()
        q = ProcessingQueue(self.path, self.cfg, signer, submitter=submitter)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        o.set(DTEValue.ENV_PROD)
        o.set(DTEValue.MODEL_PRIMARY)
        o.set(DTEValue.TRANSMIT_NORMAL)
        o.set(DTEValue.COND_SETTLED)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)

        item = QueueItem(o)
        q.new(item)


    def test_queue_submitfail(self):
        signer = MockFailSigner()
        submitter = MockSubmitter()
        q = ProcessingQueue(self.path, self.cfg, signer, submitter=submitter)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        o.set(DTEValue.ENV_PROD)
        o.set(DTEValue.MODEL_PRIMARY)
        o.set(DTEValue.TRANSMIT_NORMAL)
        o.set(DTEValue.COND_SETTLED)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)

        item = QueueItem(o)
        q.new(item)


    def test_queue_resume(self):
        signer = MockFailSigner()
        submitter = MockSubmitter()
        q = ProcessingQueue(self.path, self.cfg, signer, submitter=submitter)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        o.set(DTEValue.ENV_PROD)
        o.set(DTEValue.MODEL_PRIMARY)
        o.set(DTEValue.TRANSMIT_NORMAL)
        o.set(DTEValue.COND_SETTLED)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        uu = o.get_uu()

        item = QueueItem(o)
        q.new(item)

        submitter = MockSubmitter()
        signer = MockSigner()
        q = ProcessingQueue(self.path, self.cfg, signer, submitter=submitter)
        q.resume(uu)


if __name__ == '__main__':
    unittest.main()
