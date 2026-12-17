import unittest
import tempfile
import logging
import shutil
import uuid

#from svdte.store import dtetyp_key, dte_key, Store
from svdte.store import dte_key, Store
from svdte.registry import DTEValue

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


class TestExporter():

    def export(self):
        return "foobar"


class TestDb(unittest.TestCase):

    def setUp(self):
        self.fp = tempfile.mkdtemp()
        logg.debug('store in ' + self.fp)


    def tearDown(self):
        shutil.rmtree(self.fp)


    def test_makekey(self):
        #v = dtetyp_key(DTEValue.DOC_FE, b'\x03\x04')
        v = dte_key(b'\x03\x04')
        self.assertEqual(v, b'\x02\x03\x04')
#        v = dtetyp_key(DTEValue.DOC_FE, b'\x03\x04')
#        self.assertEqual(v, b'\x03\x01\x03\x04')
#        with self.assertRaises(ValueError):
#            v = dtetyp_key(DTEValue.ENV_TEST, b'\x03\x04')


    def test_store(self):
        o = Store(self.fp)
        k = b'\x01\x02'
        v = b'\x03\x04'
        o.put(k, v)
        r = o.get(k)
        self.assertEqual(r, v)


#    def test_store_dte(self):
#        o = Store(self.fp)
#        k = uuid.uuid4()
#        v = TestExporter()
#        o.put_dte_typ(DTEValue.DOC_FE, str(k), v)
#        r = o.get_dte_typ(DTEValue.DOC_FE, str(k))
#        self.assertEqual(r, v.export())


if __name__ == '__main__':
    unittest.main()
