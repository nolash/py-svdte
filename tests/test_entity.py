import unittest
import logging

from svdte.entity import TaxEntity, InformalEntity, SelfEntity, entity_to_config, entity_deserialize
from svdte.act import Activity
from svdte.ident import Ident
from svdte.registry import DTEValue
from svdte.loc import Location, DomesticLocation
from svdte.store import Store, StoreType
from svdte.ctrl import Ctrl
from svdte.testutil import entity_mock, SVDTETestStore

logging.basicConfig(level=logging.DEBUG)


class TestEntity(SVDTETestStore, unittest.TestCase):

    def setUp(self):
        super(TestEntity, self).setUp()
        self.ident = Ident(DTEValue.IDENT_PASSPORT, '12345678')
        self.store = Store('foo', typ=StoreType.MEM)


    def test_entity_base(self):
        o = InformalEntity(name='Melvin Ferd', email='melvinferd@hotmail.com', phone='+351912345678', location=Location(country='NO'), ident=self.ident)


    def test_entity_unregistered(self):
        entity_mock(self.ctx)


    def test_entity_registered(self):
        entity_mock(self.ctx, taxer=True)


    def test_entity_ctrl_state(self):
        typ = DTEValue.DOC_FE
        loc = DomesticLocation(DTEValue.DISTRICT_CONCHAGUA, address='a la playa')
        act = Activity(DTEValue.ACT_SERVICIOS_NCP)
        ctrl = Ctrl(self.store)
        o = SelfEntity(
            name='Melvin Ferd',
            email='melvinferd@hotmail.com',
            phone='+351912345678',
            location=loc,
            ident=self.ident,
            activity=act,
            tax_number='123123123',
            registry_number='123123',
            ctrl=ctrl,
            )
        o.next_ctrl(typ)
        o.next_ctrl(typ)
        ctrl = Ctrl(self.store)
        o = SelfEntity(
            name='Melvin Ferd',
            email='melvinferd@hotmail.com',
            phone='+351912345678',
            location=loc,
            ident=self.ident,
            activity=act,
            tax_number='123123123',
            registry_number='123123',
            ctrl=ctrl,
            )
        r = o.get_ctrl(typ)
        self.assertEqual(r, 3)
        typ = DTEValue.DOC_CCFE
        o.next_ctrl(typ)
        r = o.get_ctrl(typ)
        self.assertEqual(r, 2)
        typ = DTEValue.DOC_FE
        r = o.get_ctrl(typ)
        self.assertEqual(r, 3)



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
