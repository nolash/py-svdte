import unittest
import logging
logging.basicConfig(level=logging.DEBUG)

from svdte.registry import DTEValue
from svdte.tax import Tax


class TestValues(unittest.TestCase):

    def test_split(self):
        o = Tax(DTEValue.TAX_VAT)
        r = o.tax_from(12.34)
        self.assertEqual(r, 1.42)


if __name__ == '__main__':
    unittest.main()
