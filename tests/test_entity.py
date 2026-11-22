import unittest

from svdte.entity import TaxEntity, Entity
from svdte.ident import IdentType, Ident


class TestEntity(unittest.TestCase):

    def setUp(self):
        self.ident = Ident(IdentType.PASSPORT, '12345678')


    def test_entity_base(self):
        o = Entity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='+351912345678', country='NO', ident=self.ident)


    def test_entity_unregistered(self):
        pass


    def test_entity_registered(self):
        pass


if __name__ == '__main__':
    unittest.main()
