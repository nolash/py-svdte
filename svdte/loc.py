from svdte.dte import DTEValue


class Location:
    """Represents an arbitrary geographical location.

    It is used to define location of non-domiciled entities.

    :param country: A ISO-8336 two-letter country code.
    :type country: str

    """
    def __init__(self, country, address=None):
        self.country = country
        self.addr = address


    def get_address(self):
        return self.addr


    def get_country(self):
        return self.country


class DomesticLocation(Location):
    """Represents a domiciled location.

    Administrative locations have a dedicated vocabularu, which will be used here.

    :param district: The "distrito" part of the location.
    :type district: :py:enum:`svdte.dte.DTEValue` of type :py:enum:`svdte.dte.DTECat.DISTRICT`, corresponding to `CAT-008`.
    :param municipality: The "municipio" part of the location.
    :type municipality: :py:enum:`svdte.dte.DTEValue` of type :py:enum:`svdte.dte.DTECat.MUNICIPAL`, corresponding to `CAT-013`.
    :param district: The "department" part of the location.
    :type district: :py:enum:`svdte.dte.DTEValue` of type :py:enum:`svdte.dte.DTECat.DEP`, corresponding to `CAT-012`.

    """
    def __init__(self, district, municipality, department, address=None):
        super(DomesticLocation, self).__init__('SV', address=address)
        self.dstr = district
        self.mncp = municipality
        self.dept = department


    def serialize(self):
        """Create a dict object mapped to the *location* part of the json-schema of the DTE entity.

        :return: Serialized location.
        :rtype: dict

        .. note:
            Called as part of :meth:`svdte.dte.DTE.serialize` and :meth:`svdte.dte.DTE.export`. For DTE serialization or JSON export it is not necessary to call this directly.

        .. seealso::
            py:class:`svdte.dte.Exportable`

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


def location_from_config(cfg, domestic=True):
    """Instantiate a location object from a configuation object.

    :param cfg: Configuration to read from.
    :type cfg: :py:class:`svdte.config.Cfg`
    :param domestic: Whether or not the location is domestic.
    :type domestic: boolean
    :return: Identification or nothing.
    :rtype: :py:class:`svdte.loc.Location` or :py:class:`svdte.loc.DomesticLocation` dependng.

    """
    loc = None
    if domestic:
        district = cfg.get('LOCATION_DISTRICT')
        municipality = cfg.get('LOCATION_MUNICIPALITY')
        department = cfg.get('LOCATION_DEPARTMENT')
        loc = DomesticLocation(
                getattr(DTEValue, district),
                getattr(DTEValue, municipality),
                getattr(DTEValue, department),
                address=cfg.get('LOCATION_ADDRESS'),
                    )
    else:
        loc = Location(
                cfg.get('LOCATION_COUNTRY'),
                address=cfg.get('LOCATION_ADDRESS'),
                    )
    return loc
