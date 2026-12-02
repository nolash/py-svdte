import unittest
import logging

from svdte.entity import TaxEntity, InformalEntity, entity_to_config, entity_deserialize
from svdte.act import Activity
from svdte.ident import Ident
from svdte.registry import DTEValue
from svdte.loc import Location, DomesticLocation

logging.basicConfig(level=logging.DEBUG)


class TestEntity(unittest.TestCase):

    def setUp(self):
        self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')


    def test_entity_base(self):
        o = InformalEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='+351912345678', location=Location(country='NO'), ident=self.ident)


    def test_entity_unregistered(self):
        pass


    def test_entity_registered(self):
        pass


    def test_entity_to_config(self):
        loc = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA, address='a la playa')
        act = Activity(DTEValue.ACT_SERVICIOS_NCP)
        o = TaxEntity(
            name='Melvin Ferd',
            email='melvinferd@hotmail.com',
            phone='+351912345678',
            location=loc,
            ident=self.ident,
            activity=act,
            tax_number='123123123',
            registry_number='123123',
            )
        s = entity_to_config(o)


    def test_entity_serialize(self):
        loc = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA, address='a la playa')
        act = Activity(DTEValue.ACT_SERVICIOS_NCP)
        o = TaxEntity(
            name='Melvin Ferd',
            email='melvinferd@hotmail.com',
            phone='+351912345678',
            location=loc,
            ident=self.ident,
            activity=act,
            tax_number='123123123',
            registry_number='123123',
            )
        v = o.serialize()
        oo = entity_deserialize(v)
        vv = oo.serialize()
        self.maxDiff = None
        self.assertDictEqual(v, vv)


if __name__ == '__main__':
    unittest.main()
