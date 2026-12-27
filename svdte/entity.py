"""!Natural and legal person entities, domiciled and foreign.
"""
import re
import configparser
import sys
import logging
import enum
import hashlib

from email_validator import validate_email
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


def normalize_email(s):
    v = validate_email(s, check_deliverability=False)
    return v.normalized


re_phone = r'^\+?[0-9]+$'
def normalize_phone_number(s):
    if len(s) == 0:
        raise ValueError('empty string')
    r = ''
    if s[0] == '+':
        r = '+'
        s = s[1:]
    for v in s:
        if v in '.- ':
            continue
        int(v)
        r += v

    return r


def normalize_tax_number(v):
    """!Strip tax number (NIT) of non-numeric parts, and validate the value.

    @param v Tax number
    @exception ValueError Invalid tax number value
    @return Normalized tax number as int
    @todo Move to util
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
    @todo Move to util
    """
    r = v.replace('-', '')
    if not re_registrynumber.match(r):
        raise ValueError('invalid registry number: ' + v)
    int(r)
    if len(r) > 7:
        raise ValueError('too many digits in registry number')
    return r


def entity_to_config(entity, w=sys.stdout):
    """!Generate a config entry from an `svdte.entity.Entity`.
    
    @param entity Entity to generate for.
    @param w `io.Writer` to write result to. STDOUT by default.
    """
    cfg = configparser.ConfigParser()
    
    cfg['self'] = {}
    cfg['self']['name'] = entity.name
    if entity.email:
        cfg['self']['email'] = entity.email
    if entity.phone:
        cfg['self']['phone'] = entity.phone

    cfg['ident'] = {}
    if entity.ident != None:
        cfg['ident']['typ'] = entity.ident.get_typ().name
        if entity.ident.get_value():
            cfg['ident']['uid'] =  entity.ident.get_value()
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
    """!Normalize string for use as a label.

    @param v string to normalize.
    @return normalized string
    @todo Move to util.
    @todo Remember what label is used for, if anything.
    """
    v = v.replace(' ', '')
    return v


def entity_deserialize(o):
    """!Convenience function to instantiate an entity corresponding to the content in a DTE JSON dict.

    @param o DTE JSON dict.
    @return `svdte.entity.TaxEntity` or `svdte.entity.InformalEntity` depending on the DTE JSON input.
    """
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
    @param location Any valid `svdte.dte.Location` or subclass instance.
    @param ident Optional identification information for the entity as `svdte.ident.Ident`.
    @param label Display label for the entity.
    @exception ValueError Invalid value for parameter
    @exception TypeError Invalid value for parameter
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
        """!Generate dict for use in DTE JSON.

        @see `svdte.base.Exportable.serialize`
        """
        o = {}
        o['nombre'] = self.name
        o['correo'] = self.email
        o['telefono'] = self.phone
        return o


    @staticmethod
    def deserialize(o):
        """!Instantiate Entity instance from DTE JSON dict.

        @param o DTE JSON dict.
        @return Instantiated `svdte.entity.Entity` object.
        """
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
        logg.warning('entity validation noop')
        return True


    @staticmethod
    def from_config_path(config_dir='./config'):
        """!Create an entity from a configuration file.

        @param config_dir Directory to load configuration from.
        @return Instantiated `svdte.entity.Entity` object.
        @see `svdte.config.Cfg`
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
        """!Entity name getter.

        @return str name
        """
        return self.name


    def get_phone(self):
        """!Entity phone getter.

        @return str phone
        """
        return self.phone


    def get_email(self):
        """!Entity email getter.

        @return str email 
        """
        return self.email


    def get_label(self):
        """!Entity label getter.

        @return str label
        """
        return self.label


class InformalEntity(Entity):
    """!Represents a recipient, domiciled or non-domiciled, who is not registered with tax authority.

    The entity may or may not choose to disclose identity information.
    """
    
    def serialize(self):
        """!Generate dict for use in DTE JSON.

        @see `svdte.base.Exportable.serialize`
        """
        o = super(InformalEntity, self).serialize()
        typ = None
        num = None
        
        loc = None
        if self.loc != None:
            loc = self.loc.serialize()
        o['direccion'] = loc

        # FE doc fails if emitter has ident properties
        if self.ident != None:
            typ = self.ident.get_typ().value[1]
            num = self.ident.get_value()
            o['tipoDocumento'] = typ
            o['numDocumento'] = num
        o['nrc'] = None
        o['codActividad'] = None
        o['descActividad'] = None
        return o


    @staticmethod
    def deserialize(o):
        """!Instantiate Entity instance from DTE JSON dict.

        @param o DTE JSON dict.
        @return Instantiated `svdte.entity.InformalEntity` object.
        """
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
        """!Validate all values set on the entity.

        @return Boolean; whether or not valid.
        @todo Currently a no-op, always returns True.
        """
        r = super(InformalEntity, self).validate()
        return r


    @staticmethod
    def from_config_path(config_dir='./config'):
        """!Create an entity from a configuration file.

        @param config_dir Directory to load configuration from.
        @return Instantiated `svdte.entity.InformalEntity` object.
        @see `svdte.config.Cfg`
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


class TaxEntity(InformalEntity):
    """!Represents a *domiciled recipient*, registered with the tax authority.

    Requires all parameters defined by `svdte.entity.Entity`, aswell as the ones documented here. All parameters must be named.

    @param registry_number The registry number (NRC) of the entity.
    @param tax_number The tax number (NIT) of the entity.
    @param location: The (domestic) location of the entity as `svdte.loc.DomesticLocation`.
    @param activity The economic activity of the entity as `svdte.act.Activity`.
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
        #self.loc = kwargs['location']
        self.act = kwargs['activity']
        if not isinstance(self.act, list):
            self.act = [self.act]
        self.active = 0


    def get_nit(self):
        """!Getter for tax number "NIT" (which is a string).

        @return str tax 'number'.
        """
        return self.nit


    def get_tax_number(self):
        """!Alias for get_nit()
        """
        return self.nit


    def is_same(self, entity):
        """!Compare two entities to determine if they are the same.

        @warning shallow implementation, only checks the registry number property (NRC).
        """
        return self.nrc == entity.nrc


    def get_registry_number(self):
        """!Getter for registry number "NRC" (which is a string)

        @return str registry 'number'.
        """
        return self.nrc


    def serialize(self):
        """!Generate dict for use in DTE JSON.

        @see `svdte.base.Exportable.serialize`
        """
        o = super(TaxEntity, self).serialize()
        o['nrc'] = self.nrc
        o['nit'] = self.nit
        o['nombre'] = self.name
        o['direccion'] = self.loc.serialize()
        logg.debug('num num {}'.format(o))

        act = self.current_activity()
        code = None
        desc = None
        if act != None:
            code = act.code
            desc = act.desc
        o['codActividad'] = code
        o['descActividad'] = desc
        o['nombreComercial'] = self.name
        return o


    @staticmethod
    def deserialize(o):
        """!Instantiate Entity instance from DTE JSON dict.

        @param o DTE JSON dict.
        @return Instantiated `svdte.entity.TaxEntity` object.
        """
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
        """!Add an economic activity to the entity.

        It is the caller's responsibility to preserve the ordinal sequence of the activities.

        @param v An activity as `svdte.act.Activity`.
        @see `svdte.act.Activity` and `svdte.act.ActivityType`
        """
        if len(self.act) > 3:
            raise IndexError('Max 3 activities')
        self.act.append(v)


    def use_activity(self, typ):
        """!Set which activity will be active for consecutive use.

        @param `svdte.act.ActivityType`
        @raises ValueError if wrong parameter type.
        @todo Exception if ordinal is missing.
        """
        if not isinstance(typ, ActivityType):
            raise ValueError('Must be ActivityType')
        self.active = typ.value


    def current_activity(self):
        """!Get which activity is activ for consecutive use.

        @return `svdte.dte.Activity`.
        """
        return self.act[self.active]


    def validate(self):
        """!Validate all values set on the entity.

        @return Boolean; whether or not valid.
        @todo Currently a no-op, always returns True.
        """
        r = super(TaxEntity, self).validate()
        return r


    @staticmethod
    def from_config_path(config_dir): 
        """!Create a tax entity from a configuration file.

        @param config_dir: Directory to load configuration from.
        @return Instantiated `svdte.entity.TaxEntity` object.
        @see `svdte.config.Cfg`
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
    """!Instantiates an *emitter*. The *emitter* is always domiciled and always a tax entity.

    @see `svdte.entity.TaxEntity` for description of the parameters.
    """
    def __init__(self, **kwargs):
        super(SelfEntity, self).__init__(name=kwargs.get('name'), email=kwargs.get('email'), phone=kwargs.get('phone'), location=kwargs.get('location'), label=kwargs.get('label'), registry_number=kwargs.get('registry_number'), tax_number=kwargs.get('tax_number'), activity=kwargs.get('activity'))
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
        """!Get the next "Número de Contról" for this emitter.

        Advances the state.

        @param doc Document type to generate for, a `svdte.registry.DTEValue` of type `svdte.registry.DTECat`.
        @return The "Número de Contról" string for the next valid value.
       """
        self.ctrl.next_str(doc, est=self.est, eno=self.est_no, pno=self.pos_no)


    def get_ctrl(self, doc, v=1):
        """!Get a  "Número de Contról" for this emitter.

        Will generate for an explicit serial value, or next valid value if explicit value is not given.

        Does not advance the state.

        @param doc Document type to generate for, a `svdte.registry.DTEValue` of type `svdte.registry.DTECat`.
        @param v integer value that, if set, will generate the code for that specific serial value.
        @return The "Número de Contról" string generated.
        """
        if self.ctrl == None:
            return to_ctrl(doc, self.est, self.est_no, self.pos_no, v)
        return self.ctrl.get(doc, est=self.est, eno=self.est_no, pno=self.pos_no)


    def get_ctrl_str(self, doc, v=1, year=None, env=DTEValue.ENV_TEST):
        """!Get a  "Número de Contról" for this emitter.

        Will generate for an explicit serial value, or next valid value if explicit value is not given.

        Does not advance the state.

        @param doc Document type to generate for, a `svdte.registry.DTEValue` of type `svdte.registry.DTECat`.
        @param v integer value that, if set, will generate the code for that specific serial value.
        @return The "Número de Contról" string generated.
        """
        if self.ctrl == None:
            return to_ctrl_str(doc, self.est, self.est_no, self.pos_no, v)
        return self.ctrl.get_str(doc, est=self.est, eno=self.est_no, pno=self.pos_no, year=year, env=env)


    def serialize(self):
        """!Generate dict for use in DTE JSON.

        @see `svdte.base.Exportable.serialize`
        """
        o = super(SelfEntity, self).serialize()
        o['codEstable'] = None
        o['codPuntoVenta'] = None
        return o


    @staticmethod
    def deserialize(o, store=None):
        """!Instantiate Entity instance from DTE JSON dict.

        @param o DTE JSON dict.
        @return Instantiated `svdte.entity.TaxEntity` object.
        """
        loc = location_deserialize(o)
        ident = ident_deserialize(o)
        act = activity_deserialize(o)
        ctrl = None
        if store != None:
            ctrl = Ctrl(store)
        return SelfEntity(
                name=o['nombre'],
                email=o['correo'],
                phone=o['telefono'],
                tax_number=o['nit'],
                registry_number=o['nrc'],
                location=loc,
                ident=ident,
                activity=act,
                ctrl=ctrl,
                )


    @staticmethod
    def from_config(cfg, store=None):
        """!Create the emitter entity from a configuration object.

        @param cfg Configuration object
        @return Instantiated `svdte.entity.SelfEntity` object.
        @see `svdte.config.Cfg`
        """
        ident = ident_from_config(cfg)
        act = activity_from_config(cfg)
        loc = location_from_config(cfg)
        ctrl = None
        if store != None:
            ctrl = Ctrl(store)
        return SelfEntity(
            name=cfg.get('SELF_NAME'),
            email=cfg.get('SELF_EMAIL'),
            phone=cfg.get('SELF_PHONE'),
            registry_number=cfg.get('SELF_REGISTRY_NUMBER'),
            tax_number=cfg.get('SELF_TAX_NUMBER'),
            country='SV',
            #ident=ident,
            location=loc,
            activity=act,
            ctrl=ctrl,
            )


    @staticmethod
    def from_config_path(config_dir, store=None): 
        """!Create the emitter entity from a configuration file.

        @param config_dir: Directory to load configuration from.
        @return Instantiated `svdte.entity.SelfEntity` object.
        @see `svdte.config.Cfg`
        """
        cfg = load_config(config_dir, env_prefix='SVDTE')
        return SelfEntity.from_config(cfg, store=store)


    def get_submit_domain(self):
        v = int(self.nrc).to_bytes(8, byteorder='big')
        h = hashlib.sha256()
        h.update(v)
        z = h.digest()
        return z[:20]
        

self_deserialize = SelfEntity.deserialize
