import unittest
import logging
import json
logging.basicConfig(level=logging.DEBUG)

from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.entity import TaxEntity, InformalEntity, SelfEntity
from svdte.ident import IdentType, Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.tax import Tax

logg = logging.getLogger()


class TestValues(unittest.TestCase):

    def setUp(self):
        self.ident = Ident(IdentType.PASSPORT, '12345678')
#        self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA, DTEValue.MUNICIPALITY_LA_UNION_SUR, DTEValue.DEP_LA_UNION)
        self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        self.emitter = SelfEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)


    def test_validate(self):
        o = DTE(DTEValue.DOC_CCFE, self.emitter)
        o.set(DTEValue.ENV_PROD)
        with self.assertRaises(ValueError):
            o.set(DTEValue.DONATE_MONEY)
        with self.assertRaises(PermissionError):
            o.set(DTEValue.ENV_TEST)
        o.set(DTEValue.ENV_TEST, replace=True)
        o.set(DTEValue.ENV_TEST, replace=True)


    def test_export(self):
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
        r = o.export()
        oo = DTE.imprt(r)
        rr = o.export()
        self.assertDictEqual(json.loads(r), json.loads(rr))


if __name__ == '__main__':
    unittest.main()
