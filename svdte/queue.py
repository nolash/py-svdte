"""!Lifecycle handling of DTE creation, signing, submission and notification.
"""
import json
import logging
import datetime

from shep.store.file import SimpleFileStoreFactory
from shep.persist import PersistedState

from svdte.dte import DTE
from svdte.store import dte_key

logg = logging.getLogger('queue')


# TODO: general, move paths to cfg
class ProcessingQueue:

    def __init__(self, cfg, store, signer, submitter=None, copier=None, factory=None, queue_events=True, trace=False):
        if cfg.get('QUEUE_TYPE').casefold() != 'fs':
            raise NotImplementedError('Only filesystem store is supported')
        path = cfg.get('QUEUE_BASE')
        self.factory = None
        if factory == None:
            self.factory = SimpleFileStoreFactory(path).add
        else:
            self.factory = store_factory(path)
        self.states = PersistedState(self.factory, 8, default_state='new', event_callback=self.apply_event)
        self.states.add('sign')
        self.states.add('submit')
        self.states.add('rcpt')
        self.states.add('aux')
        self.states.add('done')
        self.states.add('defer')
        self.states.add('retry')
        self.states.alias('failsign', self.states.DEFER | self.states.SIGN)
        self.states.alias('retrysign', self.states.RETRY | self.states.SIGN)
        self.states.alias('failsubmit', self.states.DEFER | self.states.SUBMIT)
        self.states.alias('retrysubmit', self.states.RETRY | self.states.SUBMIT)
        self.states.alias('failrcpt', self.states.DEFER | self.states.RCPT)
        self.states.alias('retryrcpt', self.states.RETRY | self.states.RCPT)
        self.states.alias('failaux', self.states.DEFER | self.states.AUX)
        self.states.alias('retryaux', self.states.RETRY | self.states.AUX)
        self.states.sync()
        self.trace = trace
        self.cfg = cfg
        self.cur = None
        self.signer = signer
        self.submitter = submitter
        self.copier = copier
        self.store = store
        logg.debug('processing queue in ' + path)


    def apply_event(self, k, oldstate, newstate):
        logg.debug('event {} {} -> {}'.format(k, oldstate, newstate))

    
    def verify_change(self, k, oldstate, newstate):
        return True
        

    def start(self, uu):
        dte = self.store.get_dte(uu)
        item = QueueItem(uu)
        v = item.export()
        self.states.put(uu, v)
        self.cur = item
        self.__sign(item, dte)


    def resume(self, uu):
        dte = self.store.get_dte(uu)
        k = self.states.state(uu)
        v = self.states.match(k)
        if k == self.states.DONE:
            return False

        fn = None
        if k == self.states.FAILSIGN or k == self.states.NEW:
            fn = self.__sign
        elif k == self.states.FAILSUBMIT or k == self.states.SIGN:
            fn = self.__submit
        elif k == self.states.FAILRCPT or k == self.states.SUBMIT:
            fn = self.__copies
        elif k == self.states.FAILAUX or k == self.states.RCPT:
            fn = self.__aux
        else:
            raise AttributeError('invalid resume state: ' + self.states.name(k))
        if 'DEFER' in v[1]:
            self.states.change(uu, self.states.RETRY, self.states.DEFER)
        s = self.states.get(uu)
        o = QueueItem.imprt(uu, s)
        return fn(o, dte)


    def __sign(self, item, dte):
        k = item.get_uu()
        v = self.signer.sign(dte)
        if v == None:
            self.states.move(k, self.states.FAILSIGN)
            return False
        else:
            dte.set_sign(v)
            self.store.put_dte(dte, exist_ok=True)
            r = item.export()
            logg.debug('after sign export {}'.format(r))
            self.states.replace(k, r)
            self.states.move(k, self.states.SUBMIT)
        return self.__submit(item, dte)


    def __submit(self, item, dte):
        if self.submitter == None:
            return False
        k = item.get_uu()
        pw = self.cfg.get('SUBMIT_PASSPHRASE')
        sig = dte.get_sign()
        v = self.submitter.put_signed(dte, sig, pw=pw)
        if v == None:
            self.states.move(k, self.states.FAILSUBMIT)
            return False
        else:
            dte.set_seal(v)
            self.store.put_dte(dte, exist_ok=True)
            r = item.export()
            logg.debug('after submit export {}'.format(r))
            self.states.replace(k, r)
            self.states.move(k, self.states.RCPT)
        return self.__copies(item)


    def __copies(self, item):
        return False


    def __aux(self, item):
        return False


class QueueItem:

    initial_backoff_ms = 500
    max_backoff_ms = 60000

    #def __init__(self, dte):
    def __init__(self, uu):
        # verify dte schema and serialize
        #s = dte.export()
        #o = DTE.imprt(s)
        #self.o = o.serialize()
        #self.dte = dte
        #self.k = dte.get_uu()
        self.k = uu
        self.eml = None
        self.ev = []
        self.sign = None
        self.seal = None
        self.copies = []
        self.dtnext = None
        self.fails = 0
        #self.set_sign = self.dte.set_sign
        #self.set_submit = self.dte.set_seal


#    def get_dte(self):
#        return self.dte
   

    def get_uu(self):
        #return self.o['identificacion']['codigoGeneracion']
        return self.k


    @staticmethod
    def deserialize_for(uu, o):
        #        dte = DTE.deserialize(o['dte'])
        #r = QueueItem(dte)
        r = QueueItem(uu)
        r.eml = o['rcpt_email']
        for v in o['copies']:
            r.append(self.copies, v)
        for v in o['trace']:
            r.append(self.ev, v)
        return r


    def serialize(self):
        o = {
                #'dte': self.dte.serialize(include_certifications=True),
                'rcpt_email': self.eml,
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

    
    @staticmethod
    def imprt(uu, s):
        o = json.loads(s)
        return QueueItem.deserialize_for(uu, o)


    def export(self):
        return json.dumps(self.serialize())


    def add_event(self, v):
        if not isinstance(v, str):
            raise ValueError('event must be string')
        self.ev.append('{} {}'.format(datetime.datetime.now(datetime.timezone.utc), v))
