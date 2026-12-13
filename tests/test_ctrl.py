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
        self.assertEqual(v, 'DTE-01-M001-P001-000000000000001')


if __name__ == '__main__':
    unittest.main()

