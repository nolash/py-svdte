import unittest
import logging
import json


from svdte.tax import Tax
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.entity import TaxEntity, InformalEntity, SelfEntity
from svdte.testutil import fake, dte_mock, SVDTETestFull
from svdte.context import Context

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestValues(SVDTETestFull, unittest.TestCase):

    def test_validate(self):
        o = DTE(DTEValue.DOC_CCFE, self.emitter)
        with self.assertRaises(ValueError):
            o.set(DTEValue.DONATE_MONEY)
        with self.assertRaises(PermissionError):
            o.set(DTEValue.ENV_TEST)
        o.set(DTEValue.ENV_TEST, replace=True)


    def test_export(self):
        ctx = Context(self.emitter, cfg=self.cfg)
        recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        o = dte_mock(ctx, typ=DTEValue.DOC_CCFE)
        #o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        #tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        #v = DTELine(12.123421, 'Very unhealthy food', '42')
        #o.add_line(v)
        #o.add_payment(DTEValue.PAY_CASH, 12.12)
        r = o.export()
        oo = DTE.imprt(r)
        rr = o.export()
        self.assertDictEqual(json.loads(r), json.loads(rr))


    def test_ctrl(self):
        recipient = TaxEntity(name=fake.company(), email=fake.email(), phone=fake.phone_number(), country='SV', ident=self.ident, registry_number=fake.nrc(), tax_number=fake.nit(), location=self.location, activity=self.activity)
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        v = DTELine(12.123421, 'Very unhealthy food', '42')
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, 12.12)
        o.commit()

        recipient = TaxEntity(name=fake.company(), email=fake.email(), phone=fake.phone_number(), country='SV', ident=self.ident, registry_number=fake.nrc(), tax_number=fake.nit(), location=self.location, activity=self.activity)
        logg.debug('recipient {}'.format(recipient))
        o = DTE(DTEValue.DOC_CCFE, self.emitter, recipient=recipient)
        tax = Tax(DTEValue.TAX_TOURIST_ACCOM)
        price = fake.line_price()
        v = DTELine(price, fake.product_name(), fake.line_product_number())
        o.add_line(v)
        o.add_payment(DTEValue.PAY_CASH, price)
        o.commit()

        r = self.ctrl.get(DTEValue.DOC_CCFE)
        self.assertEqual(r, 3)

if __name__ == '__main__':
    unittest.main()
