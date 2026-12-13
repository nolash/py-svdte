"""!Person and legal entities, domiciled and foreign.
"""
import re
import configparser
import sys
import logging
import enum

from svdte.registry import DTEValue, DTECtrl
from svdte.ident import ident_from_config, ident_deserialize
from svdte.act import activity_from_config, ActivityType, activity_deserialize
from svdte.loc import location_from_config, location_deserialize
from svdte.config import load_config
from svdte.ctrl import to_ctrl_str

re_taxnumber = re.compile('^[0-9]{9}[0-9]*$')
re_registrynumber = re.compile('^[0-9]{2}[0-9]*$')
re_labelchar = re.compile('[0-9][a-z][A-Z]')

logg = logging.getLogger('entity')


class Division(enum.Enum):

    MAIN = 1


def normalize_tax_number(v):
    """!Strip tax number (NIT) of non-numeric parts, and validate the value.

    @param v Tax number
    @exception ValueError Invalid tax number value
    @return Normalized tax number as int
    """
    r = v.replace('-', '')
    if not re_taxnumber.match(r):
        raise ValueError('invalid tax number: ' + v)
    return r


def normalize_registry_number(v):
    """!Strip tax number (NIT) of non-numeric parts, and validate the value.

    @param v Tax number
    @exception ValueError Invalid tax number value
    @return Normalized registry number as int
    """
    r = v.replace('-', '')
    if not re_registrynumber.match(r):
        raise ValueError('invalid registry number: ' + v)
    int(r)
    if len(r) > 7:
        raise ValueError('too many digits in registry number')
    return r


def entity_to_config(entity, w=sys.stdout):
    cfg = configparser.ConfigParser()
    
    cfg['self'] = {}
    cfg['self']['name'] = entity.name
    if entity.email:
        cfg['self']['email'] = entity.email
    if entity.phone:
        cfg['self']['phone'] = entity.phone

    cfg['ident'] = {}
    cfg['ident']['typ'] = entity.ident.typ.name
    if entity.ident.value:
        cfg['ident']['uid'] =  entity.ident.value
    if entity.ident.desc:
        cfg['ident']['description'] = entity.ident.desc

    cfg['location'] = {}
    cfg['location']['country'] = entity.loc.country
    if entity.loc.addr:
        cfg['location']['address'] = entity.loc.addr

    if not entity.taxable:
        return

    cfg['self']['tax_number'] = entity.nit
    cfg['self']['registry_number'] = entity.nrc
    loc = entity.loc.get()
    cfg['location']['district'] = loc[0].name
    cfg['location']['department'] = loc[1].name
    cfg['location']['municipality'] = loc[2].name
    cfg['activity'] = {}
    k = ['primary', 'secondary', 'tertiary']
    for i, v in enumerate(entity.act):
        cfg['activity'][k[i]] = v.typ.name
    cfg.write(w)


def to_label(v):
    v = v.replace(' ', '')
    return v


def entity_deserialize(o):
    if o['nit'] != None:
        return TaxEntity.deserialize(o)
    else:
        return InformalEntity.deserialize(o)
        

class Entity:
    """!Base class for all entities for use with DTE asset generation.

    Instantiated directly, this can represent a *recipient* that is not domiciled.

    If identification information is not given, the type of documentation will be set to "OTHER" with no further details.

    @param name The entity name.
    @param email The entity email.
    @param phone The entity phone number.
    @param country ISO-3316 alpha-2 country code.
    @param ident Optional identification information for the entity as \ref ident:Ident "svdte.ident.Ident".
    @exception ValueError Invalid value for parameter
    @exception TypeError Invalid value for parameter
    @todo Allow optional use of :py:class:`svdte.loc.Location` to define a non-domiciled location.
    """
    def __init__(self, name=None, email=None, phone=None, location=None, ident=None, label=None):
        self.name = name
        self.email = email
        self.phone = phone
        self.ident = ident
        self.loc = location
        self.err = []
        if label == None:
            label = to_label(name)
        self.label = label
        self.taxable = False


    def serialize(self):
        """!@see \ref base::Exportable.serialize
        """
        o = {}
        o['nombre'] = self.name
        o['correo'] = self.email
        o['telefono'] = self.phone
        return o


    @staticmethod
    def deserialize(o):
        return Entity(
                name=o['nombre'],
                email=o['correo'],
                phone=o['telefono'],
                )


    def validate(self):
        """!Validate all values set on the entity.

        @return Boolean; whether or not valid.
        @todo Currently a no-op, always returns True.
        """
        return True


    @staticmethod
    def from_config_path(config_dir='./config'):
        """!Create an entity from a configuration file.

        @param config_dir Directory to load configuration from.
        @return \ref Entity
        @seealso \ref config::Cfg
        """
        cfg = load_config(config_dir, env_prefix='SVDTERCP')
        ident = ident_from_config(cfg)
        loc = location_from_config(cfg)
        o = Entity(
                name=cfg.get('SELF_NAME'),
                email=cfg.get('SELF_EMAIL'),
                phone=cfg.get('SELF_PHONE'),
                location=loc,
                )
        return o


    def get_name(self):
        return self.name


class InformalEntity(Entity):
    """!Represents a recipient, domiciled or non-domiciled, who is not registered with tax authority.

    The entity may or may not choose to disclose identity information.
    """
    
    def serialize(self):
        """!@see \ref base::Exportable.serialize
        """
        o = super(InformalEntity, self).serialize()
        typ = None
        num = none
        if self.ident != None:
            typ = self.ident.get_typ().value[1]
            num = self.ident.get_value()

        loc = None
        if self.loc != None:
            loc = self.loc.serialize()
        o['direccion'] = loc
        o['tipoDocumento'] = typ
        o['numDocumento'] = num
        o['nrc'] = None
        o['codActividad'] = None
        o['descActividad'] = None
        return o


    @staticmethod
    def deserialize(o):
        loc = location_deserialize(o)
        ident = ident_deserialize(o)
        return InformalEntity(
                name=o['nombre'],
                email=o['correo'],
                phone=o['telefono'],
                location=loc,
                ident=ident,
                )


    def validate(self):
        """!@see \ref base::Exportable.validate
        """
        r = super(InformalEntity, self).validate()
        return r


    @staticmethod
    def from_config_path(config_dir='./config'):
        """!Create an entity from a configuration file.

        @param config_dir Directory to load configuration from.
        @return \ref entity::InformalEntity
        @see \ref config::Cfg
        """
        cfg = load_config(config_dir, env_prefix='SVDTERCP')
        ident = ident_from_config(cfg)
        loc = location_from_config(cfg)
        o = InformalEntity(
                name=cfg.get('SELF_NAME'),
                email=cfg.get('SELF_EMAIL'),
                phone=cfg.get('SELF_PHONE'),
                location=loc,
                )
        return o


class TaxEntity(Entity):
    """!Represents a domiciled *recipient*, registered with the tax authority.

    Requires all parameters defined by :py:class:`svdte.entity.Entity`, aswell as the ones documented here. All parameters must be named.

    @param registry_number The registry number (NRC) of the entity.
    @param tax_number The tax number (NIT) of the entity.
    @param location: The (domestic) location of the entity as \ref loc::DomesticLocation "svdte.loc.DomesticLocation".
    @param activity The economic activity of the entity as \ref act::Activity "svdte.act.Activity".
    """
    def __init__(self, **kwargs):
        country = 'SV'
        if kwargs.get('country') != None:
            country = kwargs.get('country')
        super(TaxEntity, self).__init__(name=kwargs.get('name'), email=kwargs.get('email'), phone=kwargs.get('phone'), location=kwargs.get('location'), ident=kwargs.get('ident'), label=kwargs.get('label'))
        self.taxable = True
        v = kwargs['registry_number']
        self.nrc = normalize_registry_number(v)
        v = kwargs['tax_number']
        self.nit = normalize_tax_number(v)
        self.loc = kwargs['location']
        self.act = kwargs['activity']
        if not isinstance(self.act, list):
            self.act = [self.act]
        self.active = 0


    def get_nit(self):
        return self.nit


    def get_tax_number(self):
        return self.nit


    def is_same(self, entity):
        return self.nrc == entity.nrc


    def get_registry_number(self):
        return self.nrc


    def serialize(self):
        """!@see \ref base::Exportable.serialize
        """
        o = super(TaxEntity, self).serialize()
        o['nrc'] = self.nrc
        o['nit'] = self.nit
        o['nombreComercial'] = self.name
        o['direccion'] = self.loc.serialize()

        act = self.current_activity()
        code = None
        desc = None
        if act != None:
            code = act.code
            desc = act.desc
        o['codActividad'] = code
        o['descActividad'] = desc
        return o


    @staticmethod
    def deserialize(o):
        loc = location_deserialize(o)
        ident = ident_deserialize(o)
        act = activity_deserialize(o)
        return TaxEntity(
                name=o['nombre'],
                email=o['correo'],
                phone=o['telefono'],
                tax_number=o['nit'],
                registry_number=o['nrc'],
                location=loc,
                ident=ident,
                activity=act,
                )


    def add_activity(self, v):
        if len(self.act) > 3:
            raise IndexError('Max 3 activities')
        self.act.append(v)


    def use_activity(self, typ):
        if not isinstance(typ, ActivityType):
            raise ValueError('Must be ActivityType')
        self.active = typ.value


    def current_activity(self):
        return self.act[self.active]


    def validate(self):
        """!@see \ref base::Exportable.validate
        """
        r = super(TaxEntity, self).validate()
        return r


    @staticmethod
    def from_config_path(config_dir): 
        """!Create the entity from a configuration file.

        @param config_dir: Directory to load configuration from.
        @return \ref entity::TaxEntity
        @see \ref config::Cfg
        """
        cfg = load_config(config_dir, env_prefix='SVDTERCP')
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
    """!Instantiates an *emitter*. The *emitter* is always domiciled.

    See \ref entity::TaxEntity for description of the paramteres.
    """

    def __init__(self, **kwargs):
        super(SelfEntity, self).__init__(**kwargs)
        self.est = DTEValue.EST_HEAD
        self.est_no = kwargs.get('eno')
        if self.est_no == None:
            self.est_no = 1
        self.pos_no = kwargs.get('pno')
        if self.pos_no == None:
            self.pos_no = 1
        self.ctrl = None
        ctrl = kwargs.get('ctrl')
        if ctrl != None:
            self.ctrl = ctrl


    #def get_ctrl_suffix(self):
    #    est = getattr(DTECtrl, 'EST' + self.est.value[1]).value
    #    s = '{}{:03d}P{:03d}-{:015d}'.format(est, self.est_no, self.pos, self.ctrl)
    #    return s
    def next_ctrl(self, doc):
        self.ctrl.next_str(doc, est=self.est, eno=self.est_no, pno=self.pos_no)


    def get_ctrl_str(self, doc, v=1):
        if self.ctrl == None:
            return to_ctrl_str(doc, self.est, self.est_no, self.pos_no, v)
        return self.ctrl.get_str(doc, est=self.est, eno=self.est_no, pno=self.pos_no)

    def serialize(self):
        """!@see \ref base::Exportable.serialize
        """
        o = super(SelfEntity, self).serialize()
        o['codEstable'] = None
        o['codPuntoVenta'] = None
        return o


    @staticmethod
    def deserialize(o):
        loc = location_deserialize(o)
        ident = ident_deserialize(o)
        act = activity_deserialize(o)
        return SelfEntity(
                name=o['nombre'],
                email=o['correo'],
                phone=o['telefono'],
                tax_number=o['nit'],
                registry_number=o['nrc'],
                location=loc,
                ident=ident,
                activity=act,
                )


    @staticmethod
    def from_config(cfg):
        """!Create the entity from a configuration object.

        @param cfg Configuration object
        @return \ref entity::SelfEntity
        @see \ref config::Cfg
        """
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


    @staticmethod
    def from_config_path(config_dir): 
        """!Create the entity from a configuration file.

        @param config_dir: Directory to load configuration from.
        @return \ref entity::SelfEntity
        @see \ref config::Cfg
        """
        cfg = load_config(config_dir, env_prefix='SVDTE')
        return SelfEntity.from_config(cfg)
        

self_deserialize = SelfEntity.deserialize
