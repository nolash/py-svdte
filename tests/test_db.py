import unittest

from svdte.store import dtetyp_key
from svdte.dte import DTEValue


class TestDb(unittest.TestCase):

    def test_makekey(self):
        v = dtetyp_key(DTEValue.DOC_INVOICE)
        self.assertEqual(v, b'\x02\x01')
        with self.assertRaises(ValueError):
            v = dtetyp_key(DTEValue.ENV_TEST)


if __name__ == '__main__':
    unittest.main()
