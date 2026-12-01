"""!Session context 
"""
from .entity import SelfEntity
from .ident import Ident, IdentType
from .loc import DomesticLocation
from .config import load_config


class Context:
    """!Helper object to facilitate context bewteen DTE generations.

    @param entity The \ref entity::SelfEntity "svdte.entity.SelfEntity" to use as *emitter* in the context.
    @todo Only encapsulates emitter entitiy for now. 
    """
    def __init__(self, entity):
        self.o = entity
        self.rcpt = None


    def from_config_path(config_dir='.config'):
        """!Instantiate emitter from configuration file.

        @param config_dir COnfiguration dir to read from.
        @return Context
        """
        o = SelfEntity.from_config_path(config_dir)
        ctx = Context(o)
        return ctx


    def emitter(self):
        """!Return the context emitter

        @return emitter as \ref entity::SelfEntity "svdte.entity.SelfEntity"
        """
        return self.o


    def set_recipient(self, recipient):
        """!Set the recipient for the context.

        There can be only one at a time.

        @param recipient The recipient \ref entity.InformalEntity or \ref entity.TaxEntity to set.
        """
        self.rcpt = recipient


    def recipient(self):
        """!Return the context recipient 

        @return recipient as \ref entity.InformalEntity or \ref entity.TaxEntity.
        """
        return self.rcpt



    def set_activity_type(self, typ):
        self.o.use_activity(typ)


    def __str__(self):
        return "DTEContext with " + str(self.o)
