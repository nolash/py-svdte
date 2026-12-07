import unittest
import tempfile
import shutil
import logging

from svdte.queue import ProcessingQueue, QueueItem
from svdte.dte import DTE
from svdte.entity import TaxEntity, SelfEntity
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.tax import Tax


logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestQueue(unittest.TestCase):

    def setUp(self):
        self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        self.emitter = SelfEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        self.path = tempfile.mkdtemp()
        self.q = ProcessingQueue(self.path)

    
    def tearDown(self):
        #shutil.rmtree(self.path)
        pass


    def test_queue_move(self):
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
        self.q.new(item)



if __name__ == '__main__':
    unittest.main()
