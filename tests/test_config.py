import logging
import unittest
import os

from svdte.testutil import SVDTETestBase

logging.basicConfig(level=logging.DEBUG)

test_path = os.path.realpath(os.path.dirname(__file__))
test_config_path = os.path.join(test_path, 'config')


class TestConfig(SVDTETestBase, unittest.TestCase):

    def test_context_from_config(self):
        pass


if __name__ == '__main__':
    unittest.main()
        
