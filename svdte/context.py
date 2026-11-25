from .entity import SelfEntity
from .ident import Ident, IdentType
from .loc import DomesticLocation
from .config import load_config
from .act import Activity, ActivityType


class Context:

    def __init__(self, entity):
        self.o = entity


    def from_config_path(config_dir='.config'):
        o = SelfEntity.from_config_path(config_dir)
        ctx = Context(o)
        return ctx


    def __str__(self):
        return "DTEContext with " + str(self.o)
