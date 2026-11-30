import unittest
import logging

from svdte.search import Search
from svdte.dte.registry import DTECat

logging.basicConfig(level=logging.DEBUG)


class TestSearch(unittest.TestCase):

        def test_search(self):
            o = Search()
            r = o.get('inform')
            self.assertEqual(len(r), 2)


        def test_search_name(self):
            o = Search()
            r = o.get_name('ncha')
            self.assertEqual(len(r), 1)
            r = o.get_name('ncha', DTECat.DISTRICT)
            self.assertEqual(len(r), 1)
            r = o.get_name('ncha', DTECat.DOC)
            self.assertEqual(len(r), 0)


if __name__ == '__main__':
    unittest.main()
