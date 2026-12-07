import json
import logging
import datetime

from shep.store.file import SimpleFileStoreFactory
from shep.persist import PersistedState

from svdte.dte import DTE

logg = logging.getLogger('queue')


# TODO: general, move paths to cfg
class ProcessingQueue:

    def __init__(self, path, cfg, signer, submitter=None, copier=None, store_factory=None, store_events=True, trace=False):
        self.store_factory = None
        if store_factory == None:
            self.store_factory = SimpleFileStoreFactory(path).add
        else:
            self.store_factory = store_factory(path)
        self.states = PersistedState(self.store_factory, 8, default_state='new', event_callback=self.apply_event)
        self.states.add('signed')
        self.states.add('submit')
        self.states.add('account')
        self.states.add('recipient')
        self.states.add('done')
        self.states.add('rejected')
        self.states.add('deferred')
        self.states.alias('waitsubmit', self.states.DEFERRED | self.states.SUBMIT)
        self.states.alias('failsubmit', self.states.REJECTED | self.states.SUBMIT)
        self.states.alias('waitrcpt', self.states.DEFERRED | self.states.RECIPIENT)
        self.states.alias('failrcpt', self.states.REJECTED | self.states.RECIPIENT)
        self.states.alias('waitaccount', self.states.DEFERRED | self.states.ACCOUNT)
        self.states.alias('failaccount', self.states.REJECTED | self.states.ACCOUNT)
        self.trace = trace
        self.cfg = cfg
        self.cur = None
        self.signer = signer
        self.submitter = submitter
        self.copier = copier
        logg.debug('processing queue in ' + path)


    def apply_event(self, k, oldstate, newstate):
        logg.debug('event {} {} -> {}'.format(k, oldstate, newstate))

    
    def verify_change(self, k, oldstate, newstate):
        return True
        

    def new(self, item):
        if not isinstance(item, QueueItem):
            raise ValueError('must be queueitem')
        v = item.export()
        self.states.put(item.get_uu(), v)
        self.cur = item
        self.__sign(item)


    def __sign(self, item):
        k = item.get_uu()
        pw = self.cfg.get('SIGN_PASSPHRASE')
        if self.signer.sign(item.get_dte(), pw):
            v = item.export()
            self.states.replace(k, v)
            self.states.next(k)
        self.__submit(item)


    def __submit(self, item):
        self.__copies(item)


    def __copies(self, item):
        pass


class QueueItem:

    def __init__(self, dte):
        # verify dte schema and serialize
        #s = dte.export()
        #o = DTE.imprt(s)
        #self.o = o.serialize()
        self.dte = dte
        self.k = dte.get_uu()
        self.eml = None
        self.ev = []
        self.sign = None
        self.seal = None
        self.copies = []


    def get_dte(self):
        return self.dte
   

    def get_uu(self):
        #return self.o['identificacion']['codigoGeneracion']
        return self.k


    def serialize(self):
        o = {
                'dte': self.dte.serialize(),
                'rcpt_email': self.eml,
                'signature': self.sign,
                'seal': self.seal,
                'copies': self.copies,
                'last_error': self.get_last_err(),
                'trace': self.ev,
                }
        return o


    def get_last_err(self):
        l = len(self.ev)
        if l > 0:
            return self.ev[l-1]
        return None


    def export(self):
        return json.dumps(self.serialize())


    def add_event(self, v):
        if not isinstance(v, str):
            raise ValueError('event must be string')
        self.ev.append('{} {}'.format(datetime.datetime.now(datetime.timezone.utc), v))
