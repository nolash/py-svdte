import logging
import unittest
import os

from svdte.config import load_config
from svdte.receipt.email import ReceiptEmail
from svdte.dte import DTE, DTELine
from svdte.entity import SelfEntity, TaxEntity
from svdte.registry import DTEValue
from svdte.tax import Tax
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity

test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestRcptEmail(unittest.TestCase):

    def setUp(self):
        self.cfg = load_config(config_path)
        self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        self.emitter = SelfEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        self.rcpt = ReceiptEmail(self.cfg)


    @unittest.skipUnless(bool(os.environ.get('SMTPTEST')), 'requires smtp server')
    def test_connect(self):
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        dte = o
        r = self.rcpt.probe()
        self.assertTrue(r)
        self.rcpt.send(dte)


if __name__ == '__main__':
    unittest.main()
