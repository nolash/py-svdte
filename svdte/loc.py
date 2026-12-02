"""!Administrative and geographical locations.
"""
from svdte.registry import location_link, DTEValue


def location_deserialize(o):
    v = o.get('direccion')
    addr = None
    if v != None:
        addr = v['complemento']
    loc = Location(v.get('codPais'), addr)
    return loc


class Location:
    """!Represents an arbitrary geographical location.

    It is used to define location of non-domiciled entities.

    @param country A ISO-3166 alpha-2 country code.
    """
    def __init__(self, country, address=None):
        self.country = country
        self.addr = address


    def get_address(self):
        return self.addr


    def get_country(self):
        return self.country


class DomesticLocation(Location):
    """!Represents a domiciled location.

    Administrative locations have a dedicated vocabularu, which will be used here.

    The municipality and department will be automatically associated.

    @param district The "distrito" part of the location. (\ref svdte::dte::registry::DTEValue "svdte.dte.DTEValue) of type \ref svdte::dte::registry::DTECat "svdte.dte.DTECat.DISTRICT", corresponding to `CAT-008`.)
    """
    #def __init__(self, district, municipality, department, address=None):
    def __init__(self, district, address=None):
        super(DomesticLocation, self).__init__('SV', address=address)
        v = location_link(district.name)
        self.dstr = district
        #self.mncp = municipality
        self.mncp = getattr(DTEValue, v[0])
        #self.dept = department
        self.dept = getattr(DTEValue, v[1])


    def get(self):
        return (self.dstr, self.mncp, self.dept,)


    def serialize(self):
        """!Create a dict object mapped to the *location* part of the json-schema of the DTE entity.

        @return Serialized location as dict.
        @note Called as part of \ref DTE.serialize "svdte.dte.DTE.serialize" and \ref base.Exportable.export "svdte.dte.DTE.export". For DTE serialization or JSON export it is not necessary to call this directly.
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

    def __str__(self):
        return "{}, {}, {}".format(
                self.dstr.value[2],
                self.mncp.value[2],
                self.dept.value[2],
                )


def location_from_config(cfg, domestic=True):
    """!Instantiate a location object from a configuation object.

    @param cfg Configuration to read from. \ref config::Cfg "svdte.config.Cfg"
    @param domestic Boolean indicating whether or not the location is domestic.
    @return Location as either \ref loc::Location "svdte.loc.Location" or \ref loc::DomesticLocation "svdte.loc.DomesticLocation", or `None`.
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
