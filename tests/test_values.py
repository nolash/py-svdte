import unittest
import logging
import json

from faker import Faker
from faker.providers import company as fake_company
from faker.providers import phone_number as fake_phone

from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.entity import TaxEntity, InformalEntity, SelfEntity
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.tax import Tax
from svdte.store import Store, StoreType
from svdte.ctrl import Ctrl

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()

fake = Faker('es_ES')
fake.add_provider(fake_company)
fake.add_provider(fake_phone)


class TestValues(unittest.TestCase):

    def setUp(self):
        self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        self.location = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA)
        self.activity = Activity('ACT_ALOJAMIENTO_NCP')
        store = Store(None, typ=StoreType.MEM)
        self.ctrl = Ctrl(store)
        self.emitter = SelfEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='91234567', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity, ctrl=self.ctrl)


    def test_validate(self):
        o = DTE(DTEValue.DOC_CCFE, self.emitter)
        with self.assertRaises(ValueError):
            o.set(DTEValue.DONATE_MONEY)
        with self.assertRaises(PermissionError):
            o.set(DTEValue.ENV_TEST)
        o.set(DTEValue.ENV_TEST, replace=True)


    def test_export(self):
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        r = o.export()
        oo = DTE.imprt(r)
        rr = o.export()
        self.assertDictEqual(json.loads(r), json.loads(rr))


    def test_ctrl(self):

        recipient = TaxEntity(name=fake.company(), email=fake.email(), phone=fake.phone_number(), country='SV', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        o.commit()

        recipient = TaxEntity(name=fake.company(), email=fake.email(), phone=fake.phone_number(), country='SV', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        o.commit()

        r = self.ctrl.get(DTEValue.DOC_CCFE)
        self.assertEqual(r, 3)

if __name__ == '__main__':
    unittest.main()
