import unittest
import logging
import os
import datetime

from svdte import tz
from svdte.registry import DTEValue
from svdte.store import Store, StoreType
from svdte.ctrl import Ctrl, from_ctrl_str
from svdte.testutil import dte_mock, SVDTETestStore
from svdte.dte import ctrl_from_dte

test_path = os.path.realpath(os.path.dirname(__file__))
config_path = os.path.join(test_path, 'config')

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestCtrl(SVDTETestStore, unittest.TestCase):
    
    def test_ctrl_next(self):
        o = Ctrl(self.store)
        v = o.next_str(DTEValue.DOC_FE)
        self.assertEqual(v, 'DTE-01-M001P001-000000000000001')


    def test_ctrl_specd(self):
        o = Ctrl(self.store)
        o.next_str(DTEValue.DOC_CCFE, DTEValue.EST_INDOOR, eno=42, pno=13)
        v = o.next_str(DTEValue.DOC_CCFE, DTEValue.EST_INDOOR, eno=42, pno=13)
        self.assertEqual(v, 'DTE-03-B042P013-000000000000002')


    def test_ctrl_parse(self):
        v = from_ctrl_str('DTE-03-B042P013-000000000000002', year=1984)
        self.assertEqual(v[0], DTEValue.DOC_CCFE)
        self.assertEqual(v[1], DTEValue.EST_INDOOR)
        self.assertEqual(v[2], 42)
        self.assertEqual(v[3], 13)
        self.assertEqual(v[4], 2)
        self.assertEqual(v[5], 1984)

        o = dte_mock(self.ctx)
        o.serialize()
        dt = o.get_datetime()
        v = ctrl_from_dte(o)
        self.assertEqual(v[0], DTEValue.DOC_FE)
        self.assertEqual(v[1], DTEValue.EST_HEAD)
        self.assertEqual(v[2], 1)
        self.assertEqual(v[3], 1)
        self.assertEqual(v[4], 1)
        self.assertEqual(v[5], dt.year)

if __name__ == '__main__':
    unittest.main()

