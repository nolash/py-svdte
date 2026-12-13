import unittest
import logging

from svdte.registry import DTEValue
from svdte.store import Store, StoreType
from svdte.ctrl import Ctrl

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestCtrl(unittest.TestCase):

    def setUp(self):
        self.store = Store(None, typ=StoreType.MEM)

    
    def test_ctrl_next(self):
        o = Ctrl(self.store)
        v = o.next_str(DTEValue.DOC_FE)
        self.assertEqual(v, 'DTE-01-M001P001-000000000000001')


    def test_ctrl_specd(self):
        o = Ctrl(self.store)
        o.next_str(DTEValue.DOC_CCFE, DTEValue.EST_INDOOR, eno=42, pno=13)
        v = o.next_str(DTEValue.DOC_CCFE, DTEValue.EST_INDOOR, eno=42, pno=13)
        self.assertEqual(v, 'DTE-03-B042P013-000000000000002')


if __name__ == '__main__':
    unittest.main()

