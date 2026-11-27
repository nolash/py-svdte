import re

from svdte.dte import DTEValue
from svdte.ident import ident_from_config
from svdte.act import activity_from_config
from svdte.loc import location_from_config
from svdte.config import load_config

re_taxnumber = re.compile('^[0-9]{9}[0-9]*$')
re_registrynumber = re.compile('^[0-9]{2}[0-9]*$')


def normalize_taxnumber(v):
    """Strip tax number (NIT) of non-numeric parts, and validate the value.

    :param v: Tax number
    :type v: str
    :raises ValueError: Invalid tax number value
    :return: Normalized tax number
    :rtype: int

    """
    r = v.replace('-', '')
    if not re_taxnumber.match(r):
        raise ValueError('invalid tax number: ' + v)
    return r

def normalize_registrynumber(v):
    """Strip tax number (NIT) of non-numeric parts, and validate the value.

    :param v: Tax number
    :type v: str
    :raises ValueError: Invalid tax number value
    :return: Normalized registry number
    :rtype: int

    """
    r = v.replace('-', '')
    if not re_registrynumber.match(r):
        raise ValueError('invalid registry number: ' + v)
    int(r)
    if len(r) > 7:
        raise ValueError('too many digits in registry number')
    return r



class Entity:
    """Base class for all entities for use with DTE asset generation.

    Instantiated directly, this can represent a *recipient* that is not domiciled.

    If identification information is not given, the type of documentation will be set to "OTHER" with no further details.

    :param name: The entity name.
    :type name: str
    :param email: The entity email.
    :type email: str
    :param phone: The entity phone number.
    :type phone: str
    :param country: ISO-8863 two-letter country code.
    :type country: str
    :param ident: Optional identification information for the entity.
    :type ident: :py:class:`svdte.ident.Ident`
    :raises ValueError: Invalid value for parameter
    :raises TypeError: Invalid value for parameter

    .. todo::
        Allow optional use of :py:class:`svdte.loc.Location` to define a non-domiciled location.

    """
    def __init__(self, name=None, email=None, phone=None, loc=None, ident=None):
        self.name = name
        self.email = email
        self.phone = phone
        self.ident = ident
        self.loc = loc
        self.err = []


    def serialize(self):
        """Create a dict object mapped to the *recipient* part of the json-schema of the DTE.

        :return: Serialized payment.
        :rtype: dict

        .. note:
            Called as part of :meth:`svdte.dte.DTE.serialize` and :meth:`svdte.dte.DTE.export`. For DTE serialization or JSON export it is not necessary to call this directly.

        .. seealso::
            py:class:`svdte.dte.Exportable`

        """
        o = {}
        o['nombre'] = self.name
        o['correo'] = self.email
        o['telefono'] = self.phone
        return o


    def validate(self):
        """Validate all values set on the entity.

        :return: Whether or not valid.
        :rtype: boolean

        .. todo::
            Currently a no-op, always returns True.

        """
        return True


    @staticmethod
    def from_config_path(config_dir='./config'):
        """Create an entity from a configuration file.

        :param config_dir: Directory to load configuration from.
        :type config_dir: str
        :return: Entity object
        :rtype: :py:class:`svdte.entity.Entity`

        .. seealso::
            :py:class:`svdte.config.Cfg`

        """
        cfg = load_config(config_dir, env_prefix='SVDTERCP')
        ident = ident_from_config(cfg)
        loc = location_from_config(cfg)
        o = Entity(
                name=cfg.get('SELF_NAME'),
                email=cfg.get('SELF_EMAIL'),
                phone=cfg.get('SELF_PHONE'),
                loc=loc,
                )
        return o


class InformalEntity(Entity):
    """Represents a recipient, domiciled or non-domiciled, who is not registered with tax authority.

    The entity may or may not choose to disclose identity information.

    """
    
    def serialize(self):
        """Create a dict object mapped to the *recipient* part of the json-schema of the DTE.

        :return: Serialized payment.
        :rtype: dict

        .. note:
            Called as part of :meth:`svdte.dte.DTE.serialize` and :meth:`svdte.dte.DTE.export`. For DTE serialization or JSON export it is not necessary to call this directly.

        .. seealso::
            py:class:`svdte.dte.Exportable`

        """
        o = super(InformalEntity, self).serialize()
        typ = None
        num = "X"
        if self.ident == None:
            typ = DTEValue.IDENT_OTHER
        else:
            typ == self.ident.get_typ()
            if typ == None:
                typ = DTEValue.IDENT_OTHER
            else:
                num = self.ident.get_value()

        loc = None
        if self.loc != None:
            loc = self.loc.serialize()
        o['direccion'] = loc
        o['tipoDocumento'] = typ.value[1]
        o['numDocumento'] = num
        o['nrc'] = None
        o['codActividad'] = None
        o['descActividad'] = None
        return o

    
    def validate(self):
        """Validate all values set on the entity.

        :return: Whether or not valid.
        :rtype: boolean

        .. todo::
            Currently a no-op, always returns True.

        """
        r = super(InformalEntity, self).validate()
        return r


    @staticmethod
    def from_config_path(config_dir='./config'):
        """Create an entity from a configuration file.

        :param config_dir: Directory to load configuration from.
        :type config_dir: str
        :return: Entity object
        :rtype: :py:class:`svdte.entity.Entity`

        .. seealso::
            :py:class:`svdte.config.Cfg`

        """
        cfg = load_config(config_dir, env_prefix='SVDTERCP')
        ident = ident_from_config(cfg)
        loc = location_from_config(cfg)
        o = InformalEntity(
                name=cfg.get('SELF_NAME'),
                email=cfg.get('SELF_EMAIL'),
                phone=cfg.get('SELF_PHONE'),
                loc=loc,
                )
        return o


class TaxEntity(Entity):
    """Represents a domiciled *recipient*, registered with the tax authority.

    Requires all parameters defined by :py:class:`svdte.entity.Entity`, aswell as the ones documented here. All parameters must be named.

    :param registry_number: The registry number (NRC) of the entity.
    :type registry_number: str
    :param tax_number: The tax number (NIT) of the entity.
    :type tax_number: str
    :param location: The (domestic) location of the entity.
    :type location: :py:class:`svdte.loc.DomesticLocation`
    :param activity: The economic activity of the entity.
    :type actitity: :py:class:`svdte.act.Activity`

    """
    def __init__(self, **kwargs):
        country = 'SV'
        if kwargs.get('country') != None:
            country = kwargs.get('country')
        super(TaxEntity, self).__init__(name=kwargs.get('name'), email=kwargs.get('email'), phone=kwargs.get('phone'), loc=kwargs.get('loc'), ident=kwargs.get('ident'))
        v = kwargs['registry_number']
        self.nrc = normalize_registrynumber(v)
        v = kwargs['tax_number']
        self.nit = normalize_taxnumber(v)
        self.loc = kwargs['location']
        self.act = kwargs['activity']


    def serialize(self):
        """Create a dict object mapped to the *recipient* part of the json-schema of the DTE.

        :return: Serialized payment.
        :rtype: dict

        .. note:
            Called as part of :meth:`svdte.dte.DTE.serialize` and :meth:`svdte.dte.DTE.export`. For DTE serialization or JSON export it is not necessary to call this directly.

        .. seealso::
            py:class:`svdte.dte.Exportable`

        """
        o = super(TaxEntity, self).serialize()
        o['nrc'] = self.nrc
        o['nit'] = self.nit
        o['nombreComercial'] = self.name
        o['direccion'] = self.loc.serialize()
        o['codActividad'] = self.act.code
        o['descActividad'] = self.act.desc
        return o


    def validate(self):
        """Validate all values set on the entity.

        :return: Whether or not valid.
        :rtype: boolean

        .. todo::
            Currently a no-op, always returns True.

        """
        r = super(TaxEntity, self).validate()
        return r


    @staticmethod
    def from_config_path(config_dir): 
        """Create the entity from a configuration file.

        :param config_dir: Directory to load configuration from.
        :type config_dir: str
        :return: Entity object
        :rtype: :py:class:`svdte.entity.Entity`

        .. seealso::
            :py:class:`svdte.config.Cfg`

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
    """Instantiates an *emitter*. The *emitter* is always domiciled.

    See :py:class:`svdte.entity.TaxEntity` for description of the paramteres.

    """


    def serialize(self):
        """Create a dict object mapped to the *emitter* part of the json-schema of the DTE.

        :return: Serialized payment.
        :rtype: dict

        .. note:
            Called as part of :meth:`svdte.dte.DTE.serialize` and :meth:`svdte.dte.DTE.export`. For DTE serialization or JSON export it is not necessary to call this directly.

        .. seealso::
            py:class:`svdte.dte.Exportable`

        """
        o = super(SelfEntity, self).serialize()
        o['codEstable'] = None
        o['codPuntoVenta'] = None
        return o


    """Create the entity from a configuration file.

    :param config_dir: Directory to load configuration from.
    :type config_dir: str
    :return: Entity object
    :rtype: :py:class:`svdte.entity.Entity`

    .. seealso::
        :py:class:`svdte.config.Cfg`
    """
    @staticmethod
    def from_config_path(config_dir): 
        cfg = load_config(config_dir, env_prefix='SVDTE')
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
