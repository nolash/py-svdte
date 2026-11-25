import logging
import unittest
import os

from svdte.context import Context

logging.basicConfig(level=logging.DEBUG)

test_path = os.path.realpath(os.path.dirname(__file__))
test_config_path = os.path.join(test_path, 'config')


class TestConfig(unittest.TestCase):

    def test_context_from_config(self):
        ctx = Context.from_config_path(test_config_path)


if __name__ == '__main__':
    unittest.main()
        
