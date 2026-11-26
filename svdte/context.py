from .entity import SelfEntity
from .ident import Ident, IdentType
from .loc import DomesticLocation
from .config import load_config
from .act import Activity, ActivityType


class Context:
    """Helper object to facilitate context bewteen DTE generations.

    :param entity: The entity to use as *emitter* in the context.
    :type entity: :py:class:`svdte.dte.SelfEntity`
    .. todo::
        Only encapsulates emitter entitiy for now. 
    """
    def __init__(self, entity):
        self.o = entity
        self.rcpt = None


    """Instantiate emitter from configuration file.

    :param config_dir: COnfiguration dir to read from.
    :type config_dir: str
    :return: Context
    :rtype: :py:class:`svdte.context.Context`
    """
    def from_config_path(config_dir='.config'):
        o = SelfEntity.from_config_path(config_dir)
        ctx = Context(o)
        return ctx


    """Return the context emitter

    :return: emitter
    :rtype: :py:class:`svdte.entity.SelfEntity`
    """
    def emitter(self):
        return self.o


    """Set the recipient for the context.

    There can be only one at a time.

    :param recipient: The recipient entity to set.
    :type recipient: :py:class:`svdte.entity.Entity` or :py:class:`svdte.entity.TaxEntity`
    """
    def set_recipient(self, recipient):
        self.rcpt = recipient


    """Return the context recipient 

    :return: recipient
    :rtype: :py:class:`svdte.entity.Entity` or :py:class:`svdte.entity.TaxEntity`
    """
    def recipient(self):
        return self.rcpt

    def __str__(self):
        return "DTEContext with " + str(self.o)
