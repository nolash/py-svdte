import unittest
import logging
import json


from svdte.tax import Tax
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.entity import TaxEntity, InformalEntity, SelfEntity
from svdte.testutil import fake, dte_mock, entity_mock, SVDTETestFull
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
        #recipient = TaxEntity(name='Lewis Skolnick', email='vengeance@nerds.net', phone='+4749494949', country='NO', ident=self.ident, registry_number='132413-2', tax_number='1324-132312-131-2', location=self.location, activity=self.activity)
        recipient = entity_mock(self.ctx, taxer=True)
        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        r = o.export()
        oo = DTE.imprt(r)
        rr = o.export()
        logg.debug('{}\n{}\n'.format(r, rr))
        self.assertDictEqual(json.loads(r), json.loads(rr))


    def test_ctrl(self):
        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.commit()

        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.commit()

        r = self.ctrl.get(DTEValue.DOC_CCFE)
        self.assertEqual(r, 3)

if __name__ == '__main__':
    unittest.main()
