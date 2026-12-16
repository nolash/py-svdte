"""!Administrative and geographical locations.
"""
import logging

from svdte.registry import location_link, DTEValue, DTEValueReverse, DTECat
from svdte.base import ValidationType

logg = logging.getLogger('loc')


class Location:
    """!Represents an arbitrary geographical location.

    It is used to define location of non-domiciled entities.

    @param country A ISO-3166 alpha-2 country code.
    @param address A free-text address string.
    """
    def __init__(self, country, address=None):
        self.country = country
        self.addr = address


    def get_address(self):
        """!Address getter

        @return address string
        """
        return self.addr

    
    def get_country(self):
        """!Country getter

        @return country code
        """
        return self.country


    def serialize(self):
        """!Create a dict object mapped to the *location* part of the json-schema of the DTE entity.

        @return Serialized location as dict.
        @note Called as part of `svdte.dte.DTE.serialize` and `svdte.base.Exportable.export`. For DTE serialization or JSON export it is not necessary to call this directly.
        @see `svdte.base.Exportable`
        """
        addr = self.addr
        if addr == None:
            addr = "?"
        return {
                "departamento": '00',
                "municipio": '00',
                "distrito": '00',
                "complemento": addr,
                }

    @staticmethod
    def deserialize(o, validation_type=None):
        """!Instantiate a location object from dict values from DTE JSON.

        Expects the graph under the `.emisor` or `.receptor` keys.

        @param o DTE JSON dict.
        @param validation_type `svdte.schema.ValidationType` defining how DTE JSON dict structure will be validated.
        @return Instantiated `Location` object.
        """
        v = o.get('direccion')
        country = v.get('codPais')
        addr = None
        if v != None:
            addr = v['complemento']
        return Location(country, address=addr)


class VagueDomesticLocation(Location):
    """!Represents a domestic location defined by legacy administrative unit definitions.

    For example, this pertains to location definitions missing the "district" (e.g. CCFE v1), where also official municipality identifiers different from the current.

    @param municipality A `svdte.registry.DTEValue` of type `svdte.registry.DTECat.MUNICIPALITY`.
    @param department A `svdte.registry.DTEValue` of type `svdte.registry.DTECat.DEPARTMENT`.
    @param address A free-text address string.
    @warning The municipality is very likely wrong, as it needs to be connected with legacy dictionary. Same may be the case for "department." For purposes of import and export, it will still work, even if the enumeration name it resolves to will not be correct.
    """
    def __init__(self, municipality, department, address=None):
        super(VagueDomesticLocation, self).__init__('SV', address=address)
        self.version_hint = None
        self.mncp = municipality
        self.dept = department


    def get(self):
        return (None, self.mncp, self.dept,)


    def serialize(self):
        """!Create a dict object mapped to the *location* part of the json-schema of the DTE entity.

        @return Serialized location as dict.
        @note Called as part of `svdte.dte.DTE.serialize` and `svdte.base.Exportable.export`. For DTE serialization or JSON export it is not necessary to call this directly.
        @see `svdte.base.Exportable`
        """
        addr = self.addr
        if addr == None:
            addr = "?"
        return {
                "departamento": self.dept.value[1],
                "municipio": self.mncp.value[1],
                "complemento": addr,
                }


    @staticmethod
    def deserialize(o):
        """!Instantiate a `AmbiguousLocation` object from a DTE JSON dict.

        Expects the graph under the `.emisor` or `.receptor` key.

        @param o dict corresponding to DTE JSON.
        @todo Change expected graph to subgraph of `direccion` (symmetric with serialize).
        """
        v = o['direccion']
        country = v.get('codPais')
        addr = None
        if o != None:
            addr = v['complemento']

        s = getattr(DTEValueReverse, DTECat.MUNICIPALITY.name + '_' + v['municipio'])
        municipality = getattr(DTEValue, s.value)

        s = getattr(DTEValueReverse, DTECat.DEP.name + '_' + v['departamento'])
        department = getattr(DTEValue, s.value)

        return VagueDomesticLocation(municipality, department, address=addr)


    def __str__(self):
        return "{}, {}, {}".format(
                self.mncp.value[2],
                self.dept.value[2],
                self.addr.value[2],
                )


class DomesticLocation(Location):
    """!Represents a domiciled location.

    Administrative locations have a dedicated vocabulary, which will be used here.

    The municipality and department will be automatically associated.

    @param district The "distrito" part of the location, defined by a `svdte.registry.DTEValue of type `svdte.registry.DTECat.DISTRICT` (corresponding to `CAT-008`.)
    @param address A free-text address string.
    """
    def __init__(self, district, address=None):
        super(DomesticLocation, self).__init__('SV', address=address)
        v = location_link(district.name)
        self.dstr = district
        #self.mncp = municipality
        self.mncp = getattr(DTEValue, v[0])
        #self.dept = department
        self.dept = getattr(DTEValue, v[1])


    @staticmethod
    def new_exact(district, municipality, department, address=None):
        """!Instantiate a `DomesticLocation`, explicitly override municipality and department.

        @param district The "distrito" part of the location, defined by a `svdte.registry.DTEValue of type `svdte.registry.DTECat.DISTRICT` (corresponding to `CAT-008`.)
        @param district The "municipality" part of the location, defined by a `svdte.registry.DTEValue of type `svdte.registry.DTECat.MUNICIPALITY` (corresponding to `CAT-008`.)
        @param district The "department" part of the location, defined by a `svdte.registry.DTEValue of type `svdte.registry.DTECat.DEPARTMENT` (corresponding to `CAT-008`.)
        @param address A free-text address string.
        @return Instantiated `DomesticLocation`.
        """
        o = DomesticLocation(district, address=address)
        o.dstr = district
        o.mncp = municipality
        o.dept = department
        return o


    def get(self):
        """!Get the underlying `svdte.registry.DTEValue` triplet defining the location.

        @return 3-element tuple with district, municipality and department in that order.
        @see `new_exact` for further description of parameters.
        """
        return (self.dstr, self.mncp, self.dept,)


    def serialize(self):
        """!Create a dict object mapped to the *location* part of the json-schema of the DTE entity.

        @return Serialized location as dict.
        @note Called as part of `svdte.dte.DTE.serialize` and `base.Exportable.export`. For DTE serialization or JSON export it is not necessary to call this directly.
        @return DTE JSON dict ready to insert in the `identificacion.emisor
        @see base::Exportable
        """
        addr = self.addr
        if addr == None:
            addr = "?"
        return {
                "departamento": self.dept.value[1],
                "municipio": self.mncp.value[1],
                "distrito": self.dstr.value[1],
                "complemento": addr,
                }


    @staticmethod
    def deserialize(o):
        """!Deserialize a location defined in a DTE JSON using latest schema.

        @param o DTE JSON dict.
        @todo Change expected graph to subgraph of `direccion` (symmetric with serialize).
        """
        v = o['direccion']
        country = v.get('codPais')
        addr = None
        if o != None:
            addr = v['complemento']
        s = getattr(DTEValueReverse, DTECat.DISTRICT.name + '_' + v['distrito'])
        district = getattr(DTEValue, s.value)

        s = getattr(DTEValueReverse, DTECat.MUNICIPALITY.name + '_' + v['municipio'])
        municipality = getattr(DTEValue, s.value)

        s = getattr(DTEValueReverse, DTECat.DEP.name + '_' + v['departamento'])
        department = getattr(DTEValue, s.value)

        return DomesticLocation.new_exact(district, municipality, department, address=addr)

    
    def __str__(self):
        return "{}, {}, {}".format(
                self.dstr.value[2],
                self.mncp.value[2],
                self.dept.value[2],
                )


def location_from_config(cfg, domestic=True):
    """!Instantiate a location object from a configuation object.

    @param cfg Configuration to read from, of type `svdte.config.Cfg`.
    @param domestic Boolean indicating whether or not the location is domestic.
    @return Location as either `svdte.loc.Location` or `svdte.loc.DomesticLocation`, or `None` if not defined.
    """
    loc = None
    if domestic:
        district = cfg.get('LOCATION_DISTRICT')
        municipality = cfg.get('LOCATION_MUNICIPALITY')
        department = cfg.get('LOCATION_DEPARTMENT')
        loc = DomesticLocation(
                getattr(DTEValue, district),
#                getattr(DTEValue, municipality),
#                getattr(DTEValue, department),
                address=cfg.get('LOCATION_ADDRESS'),
                    )
    else:
        loc = Location(
                cfg.get('LOCATION_COUNTRY'),
                address=cfg.get('LOCATION_ADDRESS'),
                    )
    return loc


def location_deserialize(o, validation_type=ValidationType.LATEST):
    """!Convenience function for instantiating a location from a DTE JSON dict.
    
    The class instantiated is determined by the JSON dict values.

    Expectw the graph under the `.emisor` or `.receptor` key.

    @param o DTE JSON dict.
    @param validation_type `svdte.schema.ValidationType` defining how DTE JSON dict structure will be validated.
    @return Depending on input values a `Location`, `AmbiguousLocation` or `DomesticLocation`. 
    @todo Change expected graph to subgraph of `direccion` (symmetric with serialize).
    """
    loc = None
    v = o.get('direccion')
    if v != None:
        if v['departamento'] != '00':
            if v.get('distrito') == None:
                try:
                    loc = VagueDomesticLocation.deserialize(o)
                except Exception as e:
                    logg.debug('not even vague, default to just address: {}'.format(e))
                    loc = Location.deserialize(o)

            else:
                loc = DomesticLocation.deserialize(o)
        else:
            loc = Location.deserialize(o, validation_type=validation_type)
    return loc
