import re

from svdte.dte import DTEValue
from svdte.ident import ident_from_config
from svdte.act import activity_from_config
from svdte.loc import location_from_config
from svdte.config import load_config

re_taxnumber = re.compile('^[0-9]{9}[0-9]*$')


def normalize_taxnumber(v):
    r = v.replace('-', '')
    if not re_taxnumber.match(r):
        raise ValueError('invalid tax number: ' + v)
    return r


def normalize_registrynumber(v):
    r = v.replace('-', '')
    int(r)
    if len(r) > 7:
        raise ValueError('too many digits in registry number')
    return r



class Entity:

    def __init__(self, name=None, email=None, phone=None, country=None, ident=None):
        self.name = name
        self.email = email
        self.phone = phone
        self.ident = ident
        self.country = country
        self.err = []


    def serialize(self):
        o = {}
        o['nombre'] = self.name
        o['nombreComercial'] = None
        o['correo'] = self.email
        o['telefono'] = self.phone
        return o


    def validate(self):
        return True


    @staticmethod
#    def from_config_path(config_dir='./config', activity_type=ActivityType.PRIMARY):
    def from_config_path(config_dir='./config'):
        cfg = load_config(config_dir)
        ident = ident_from_config(cfg)
        loc = location_from_config(cfg)
        o = Entity(
                name=cfg.get('SELF_NAME'),
                email=cfg.get('SELF_EMAIL'),
                phone=cfg.get('SELF_PHONE'),
                country=loc.country,
                )
        return o


class TaxEntity(Entity):

    def __init__(self, **kwargs):
        country = 'SV'
        if kwargs.get('country') != None:
            country = kwargs.get('country')
        super(TaxEntity, self).__init__(name=kwargs.get('name'), email=kwargs.get('email'), phone=kwargs.get('phone'), country=country, ident=kwargs.get('ident'))
        v = kwargs['registry_number']
        self.nrc = normalize_registrynumber(v)
        v = kwargs['tax_number']
        self.nit = normalize_taxnumber(v)
        self.loc = kwargs['location']
        self.act = kwargs['activity']


    def serialize(self):
        o = super(TaxEntity, self).serialize()
        o['nrc'] = self.nrc
        o['nit'] = self.nit
        o['direccion'] = self.loc.serialize()
        o['codActividad'] = self.act.code
        o['descActividad'] = self.act.desc
        return o


    def validate(self):
        r = super(TaxEntity, self).validate()
        return r


    @staticmethod
    def from_config_path(config_dir): 
        cfg = load_config(config_dir)
        ident = ident_from_config(cfg)
        act = activity_from_config(cfg)
        loc = location_from_config(cfg)
        return TaxEntity(
            name=cfg.get('SELF_NAME'),
            email=cfg.get('SELF_EMAIL'),
            phone=cfg.get('SELF_PHONE'),
            registry_number=cfg.get('SELF_REGISTRY_NUMBER'),
            tax_number=cfg.get('SELF_TAX_NUMBER'),
            ident=ident,
            location=loc,
            activity=act,
            )


    def __str__(self):
        s = 'TaxEntity "{}" NIT {} NRC {}'.format(self.name, self.nit, self.nrc)
        return s


class SelfEntity(TaxEntity):

    def serialize(self):
        o = super(SelfEntity, self).serialize()
        o['codEstable'] = None
        o['codPuntoVenta'] = None
        return o


    @staticmethod
    def from_config_path(config_dir): 
        cfg = load_config(config_dir)
        ident = ident_from_config(cfg)
        act = activity_from_config(cfg)
        loc = location_from_config(cfg)
        return SelfEntity(
            name=cfg.get('SELF_NAME'),
            email=cfg.get('SELF_EMAIL'),
            phone=cfg.get('SELF_PHONE'),
            registry_number=cfg.get('SELF_REGISTRY_NUMBER'),
            tax_number=cfg.get('SELF_TAX_NUMBER'),
            country='SV',
            ident=ident,
            location=loc,
            activity=act,
            )
