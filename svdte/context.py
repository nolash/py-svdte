"""!Session context 
"""
import os

from .entity import SelfEntity
from .loc import DomesticLocation
from .config import load_config
from .store import Store
from .queue import ProcessingQueue


class Context:
    """!Helper object to facilitate context bewteen DTE generations.

    @param entity The \ref entity::SelfEntity "svdte.entity.SelfEntity" to use as *emitter* in the context.
    @todo Only encapsulates emitter entitiy for now. 
    """
    def __init__(self, entity, cfg=None):
        self.o = entity
#        self.submitter = None
#        self.copier = None
#        self.signer = None
        self.rcpt = None
        self.cfg = cfg

        self.rundir = cfg.get('SYS_RUNDIR')
        if self.rundir == None or len(self.rundir) == 0:
            self.rundir = os.path.join('/run/user/', str(os.getuid()), 'py-svdte')
        os.makedirs(self.rundir, exist_ok=True)

       
    def nit(self):
        return self.o.nit


    def get_rundir(self):
        return self.rundir


    def get_cfg(self, k):
        return self.cfg.get(k)

    
    @staticmethod
    def from_config_path(config_dir='.config'):
        """!Instantiate emitter from configuration file.

        @param config_dir COnfiguration dir to read from.
        @return Context
        """
        cfg = load_config(config_dir, env_prefix='SVDTE')
        o = SelfEntity.from_config(cfg)
        ctx = Context(o, cfg=cfg)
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
#
#
#    def set_signer(self, signer):
#        self.signer = signer
#
#
#    def get_signer(self):
#        return self.signer
#
#
#    def set_submitter(self, submitter):
#        self.submitter = submitter
#
#
#    def get_submitter(self):
#        return self.submitter
#
#
#    def set_copier(self, copier):
#        self.copier = copier 
#
#
#    def get_copier(self):
#        return self.copier
#

    def __str__(self):
        return "DTEContext with " + str(self.o)


class StatefulContext(Context):

    def __init__(self, entity, cfg, signer, submit=None, pre_notifier=None, post_notifier=None):
        super(StatefulContext, self).__init__(entity, cfg=cfg)

        self.signer = signer
        self.submitter = submitter
        self.pre_notifier = pre_notifier
        self.post_notifier = post_notifier

        if len(self.cfg.get('STORE_BASE')) == 0:
            fp = os.path.join('.', '.svdte/store')
            fp = os.path.realpath(fp)
            os.makedirs(fp, exist_ok=True)
            self.cfg.add(fp, 'STORE_BASE', exists_ok=True)
        typ = getattr(StoreType, self.cfg.get('STORE_TYPE'))
        self.store = Store(fp, typ=typ)
                         
        if len(self.cfg.get('QUEUE_BASE')) == 0:
            fp = os.path.join('.', '.svdte/queue')
            fp = os.path.realpath(fp)
            os.makedirs(fp, exist_ok=True)
            self.cfg.add(fp, 'QUEUE_BASE', exists_ok=True)
        typ = getattr(StoreType, self.cfg.get('QUEUE_TYPE'))
        self.queue = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
