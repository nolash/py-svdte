import os
import unittest
from unittest import mock
import logging
import tempfile

from usawa.test.mem import setup as mem_setup

from svdte.config import load_config
from svdte.context import Context 
from svdte.adapter.usawa import UsawaAdapter
from svdte.registry import DTEValue
from svdte.dte import DTE, DTELine
from svdte.entity import TaxEntity
from svdte.ident import Ident
from svdte.act import Activity
from svdte.loc import DomesticLocation
from svdte.tax import Tax
from svdte.testutil import config_path, SVDTETestGenerate, dte_mock


#test_dir = os.path.realpath(os.path.dirname(__file__))
#config_dir = os.path.join(test_dir, 'config')
usawa_dir = os.path.join(config_path, 'usawa')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestUsawaAdapter(SVDTETestGenerate, unittest.TestCase):

    def setUp(self):
        super(TestUsawaAdapter, self).setUp()
        self.ctxr = mem_setup(units=[('USD', 2,)])
        #cfgl = load_config(config_dir)
        self.ctxl = self.ctx #Context.from_config_path(config_dir)
        self.adptr = UsawaAdapter(self.ctxl, self.ctxr)
        #self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        #self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        #self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        #self.emitter = self.ctxl.emitter()


    def test_parse(self):
        #recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        #o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.set_comment('testing parser')
        tax = Tax(DTEValue.TAX_VAT)
        v = DTELine(12.13, '42', 'Very unhealthy food')
        v.add_tax(tax)
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.13)
        self.adptr.parse(o)


if __name__ == '__main__':
    unittest.main()
