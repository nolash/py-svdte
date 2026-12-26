"""!Session context 
"""
import os

from .entity import SelfEntity
from .loc import DomesticLocation
from .config import load_config
from .store import Store, StoreType
from .queue import ProcessingQueue
from .ctrl import Ctrl


class Context:
    """!Helper object to facilitate context bewteen DTE generations.

    @param entity The \ref entity::SelfEntity "svdte.entity.SelfEntity" to use as *emitter* in the context.
    @todo Only encapsulates emitter entitiy for now. 
    """
    def __init__(self, entity, cfg=None):
        self.o = entity
        self.rcpt = None
        self.cfg = cfg

        self.rundir = cfg.get('SYS_RUNDIR')
        if self.rundir == None or len(self.rundir) == 0:
            self.rundir = os.path.join('/run/user/', str(os.getuid()), 'py-svdte')
        os.makedirs(self.rundir, exist_ok=True)

        self.store = None
        self.queue = None
        self.signer = None
        self.submitter = None
        self.notifier = None

       
    def nit(self):
        return self.o.nit


    def get_rundir(self):
        return self.rundir


    def get_cfg(self, k):
        return self.cfg.get(k)


    def override_cfg(self, k, v):
        return self.cfg.add(v, k, exists_ok=True)

   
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

      
    def load_store(self):
        v = self.cfg.get('STORE_BASE')
        if not v:
            raise AttributeError('invalid store configuration')
        s = self.cfg.get('STORE_TYPE')
        typ = getattr(StoreType, s.upper())
        store = Store(v, typ=typ)
        self.set_store(store)


    def load_queue(self):
        if self.store == None:
            self.load_store()
        if not self.cfg.get('QUEUE_BASE'):
            raise AttributeError('invalid queue configuration')
        s = self.cfg.get('QUEUE_TYPE')
        queue = ProcessingQueue(self.cfg, self.store, self.signer, submitter=self.submitter, trace=self.cfg.get('SYS_DEBUG'))
        self.set_queue(queue)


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


    def set_signer(self, signer):
        if self.signer != None:
            if force:
                logg.warning('signer already set and force not set')
                return
        self.signer = signer


    def set_submitter(self, submitter, force=False):
        if self.submitter != None:
            if force:
                logg.warning('submitter already set and force not set')
                return
        self.submitter = submitter


    def set_notifier(self, notifier, force=False):
        if self.notifier != None:
            if force:
                logg.warning('notifier already set and force not set')
                return
        self.notifier = notifier


    def set_store(self, store):
        if self.store != None:
            if force:
                logg.warning('store already set and force not set')
                return
        self.store = store
        ctrl = Ctrl(store)
        # TODO: hacky, disentangle
        self.o.ctrl =ctrl


    def get_store(self):
        return self.store


    def set_queue(self, queue):
        if self.queue != None:
           if force:
                logg.warning('queue already set and force not set')
                return
        self.queue = queue


    def __str__(self):
        return "DTEContext with " + str(self.o)


#class StatefulContext(Context):
#
#    def __init__(self, entity, cfg, signer, submit=None, notifier=None):
#        super(StatefulContext, self).__init__(entity, cfg=cfg)
#
#        self.signer = signer
#        self.submitter = submitter
#        self.notifier = notifier
#
#        if len(self.cfg.get('STORE_BASE')) == 0:
#            fp = os.path.join('.', '.svdte/store')
#            fp = os.path.realpath(fp)
#            os.makedirs(fp, exist_ok=True)
#            self.cfg.add(fp, 'STORE_BASE', exists_ok=True)
#        typ = getattr(StoreType, self.cfg.get('STORE_TYPE'))
#        self.store = Store(fp, typ=typ)
#                         
#        if len(self.cfg.get('QUEUE_BASE')) == 0:
#            fp = os.path.join('.', '.svdte/queue')
#            fp = os.path.realpath(fp)
#            os.makedirs(fp, exist_ok=True)
#            self.cfg.add(fp, 'QUEUE_BASE', exists_ok=True)
#        typ = getattr(StoreType, self.cfg.get('QUEUE_TYPE'))
#        self.queue = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
#        if self.pre_notifier != None:
#            self.queue.add_callback(self.pre_notifier)
#        if self.post_notifier != None:
#            self.queue.add_callback(self.post_notifier)
