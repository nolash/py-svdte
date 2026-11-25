from .entity import SelfEntity
from .ident import Ident, IdentType
from .loc import DomesticLocation
from .config import load_config
from .act import Activity, ActivityType


class Context:

    def __init__(self, entity):
        self.o = entity


    @staticmethod
    def from_config_path(config_dir='./config', activity_type=ActivityType.PRIMARY):
        cfg = load_config(config_dir)
        
        s = cfg.get('IDENT_TYP')
        ident_typ = getattr(IdentType, s.upper())
        ident_uid = cfg.get('IDENT_UID')
        ident = Ident(ident_typ, ident_uid)

        loc = DomesticLocation(
            cfg.get('LOCATION_DISTRICT'),
            cfg.get('LOCATION_MUNICIPALITY'),
            cfg.get('LOCATION_DEPARTMENT'),
            address=cfg.get('LOCATION_ADDRESS'),
                )

        k = "ACTIVITY_" + activity_type.value.upper()
        v = cfg.get(k)
        v = 'ACT_' + v
        act = Activity(v)
        o = SelfEntity(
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
        ctx = Context(o)
        return ctx
