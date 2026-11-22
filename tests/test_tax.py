import unittest
import logging
logging.basicConfig(level=logging.DEBUG)

from svdte.dte import DTEValue
from svdte.tax import Tax


class TestValues(unittest.TestCase):

    def test_split(self):
        o = Tax(DTEValue.TAX_VAT)
        r = o.split(12.34)
        self.assertEqual(r[0], 10.74)
        self.assertEqual(r[1], 1.60)


if __name__ == '__main__':
    unittest.main()
