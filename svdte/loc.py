class Location:

    def __init__(self, country, address=None):
        self.cntr = country
        self.addr = address


class DomesticLocation(Location):

    def __init__(self, district, municipality, department, address=None):
        super(DomesticLocation, self).__init__('SV', address=address)
        self.dstr = district
        self.mncp = municipality
        self.dept = department


    def serialize(self):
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
    loc = None
    if domestic:
        loc = DomesticLocation(
                cfg.get('LOCATION_DISTRICT'),
                cfg.get('LOCATION_MUNICIPALITY'),
                cfg.get('LOCATION_DEPARTMENT'),
                address=cfg.get('LOCATION_ADDRESS'),
                    )
    else:
        loc = Location(
                cfg.get('LOCATION_COUNTRY'),
                address=cfg.get('LOCATION_ADDRESS'),
                    )
    return loc
