import unittest
import logging
logging.basicConfig(level=logging.DEBUG)

from svdte.dte import DTE, DTEType, DTEValue

logg = logging.getLogger()

class TestValues(unittest.TestCase):

    def test_validate(self):
        o = DTE(DTEType.CCFE)
        o.set(DTEValue.ENV_PROD)
        with self.assertRaises(ValueError):
            o.set(DTEValue.DONATE_MONEY)
   

if __name__ == '__main__':
    unittest.main()
