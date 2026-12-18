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
    """!Handles processing states of all DTE assets to be post-processed after creation.

    DTE assets are not handed to the processing queue directly, but fetched by an active `svdte.store.Store` instance using a unique identifier for the DTE.

    Only DTE assets with the same emitter as in the provided context (configuration) will be processed.

    The discrete processing steps to be executed in the queue are:

    * **sign** - Sign the DTE with the signer.
    * **submit** - Submit the DTE to the tax authority.
    * **rcpt** - Send a notificiation/receipt to one or more interested parties.
    * **aux** - Any additional custom steps to be completed provided by the library user.
    * **done** - All processing steps have been completed.

    During processing, each state may be or'd together with a state modifier, if processing initially failed. Theres error states are:

    * **defer** - Step failed and is temporarily halted. By default no intervention is needed.
    * **retry** - A previously halted step is being retried.

    After successful processing step, the queue item will carry the state of the next step immediately. For example, when `sign` has been successfully completed, the item state will be `submit`. There is no separate state modifier for before, during and after processing a step for the first time.

    Queue processing will halt if helper objects are not passed to the constructor. For example, submission will only happen if the "submitter" instance has been provided. Any consecutive steps will be on hold aswell until previous processing step has been completed.

    @param cfg Loaded configuration, `svdte.config.Cfg`.
    @param store Instantiated and connected store object.
    @param signer A ready-to-use `svdte.sign.Signer` instance.
    @param submitter A ready-to-use `svdte.submit.Submitter` instance.
    @param factory A ready-to-use `svdte.submit.Submitter` instance.
    @param trace If True, store a trace of state transitions in the queue item record committed to the store.
    @todo Use context instead of cfg
    @todo Provide explicit "noop" handlers to replace any steps that should be skipped.
    """
    def __init__(self, cfg, store, signer, submitter=None, factory=None, trace=False):
        if cfg.get('QUEUE_TYPE').casefold() != 'fs':
            raise NotImplementedError('Only filesystem store is supported')
        path = cfg.get('QUEUE_BASE')
        self.factory = None
        if factory == None:
            self.factory = SimpleFileStoreFactory(path).add
        else:
            self.factory = store_factory(path)
        self.states = PersistedState(self.factory, 8, default_state='new', event_callback=self.__apply_event)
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
        self.notifier = {}
        self.store = store
        logg.debug('processing queue in ' + path)


    def add_notifier(self, notifier, label=None):
        if label == None:
            label = str(notifier)
        self.notifier[label] = notifier


    def __apply_event(self, k, oldstate, newstate):
        """!Callback for handling state transitions.

        @todo Currently noop, only logs.
        """
        logg.debug('event {} {} -> {}'.format(k, oldstate, newstate))

    
    def __verify_change(self, k, oldstate, newstate):
        """!Validator to block irrational state changes.

        @todo Currently noop, always allows.
        """
        return True
        

    def start(self, uu):
        """!Start processing of a queue item.

        The DTE asset matching the identifier will be retrieved from the store. 

        This method blocks until processing has been completed or interrupted. To continue processing an interrupted queue item, `ProcessingQueue.resume` should be used instead.

        @param uu The "Código de Generación" for the DTE asset to retrieve.
        @exception FileNotFoundError No match in store for the DTE identifier.
        @exception FileExistsError DTE is already in queue.
        """
        if self.states.get(uu) != None:
            raise FileExistsError()
        dte = self.store.get_dte(uu)
        item = QueueItem(uu)
        v = item.export()
        self.states.put(uu, v)
        self.cur = item
        self.__sign(item, dte)


    def resume(self, uu):
        """!Continue processing a queue item.

        Will not retrieve a DTE asset not previously queued.

        @param uu The "Código de Generación" for the DTE asset to continue processing.
        @exception AttributeError Queue item is an invalid state and manual intervention is needed
        @return False if already completed.
        """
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
    """!Encapsulation of a DTE asset to be put into the queue.

    Keeps track of retry times, intermediary representations, notification handling and event tracing.

    @param uu The "Código de Generación" for the DTE asset this queue item wraps.
    """

    ## Minimum millisecond delay to retry processing step when interrupted.
    initial_backoff_ms = 500
    ## Maximum millisecond delay between retries.
    max_backoff_ms = 60000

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


    def get_uu(self):
        """!Getter for the "Código de Generación".

        @return "Código de Generación" as uuid string.
        """
        return self.k


    @staticmethod
    def deserialize_for(uu, o):
        """!Instantiates a `QueueItem` from the serialized record in the queue store.

        @param uu The "Código de Generación" for the DTE asset this queue item (the key in the queue store).
        @param o The serialized `QueueItem` object to connect to the `uu` (the value in the queue store).
        """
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
        """!Serialize queueitem to dict for storage in the queue store.

        @return The `QueueItem` as dict.
        """
        o = {
                #'dte': self.dte.serialize(include_certifications=True),
                'rcpt_email': self.eml,
                'copies': self.copies,
                'last_error': self.get_last_err(),
                'trace': self.ev,
                }
        return o


    def get_last_err(self):
        """!Get the last error state string in the trace.

        @return string.
        """
        l = len(self.ev)
        if l > 0:
            return self.ev[l-1]
        return None

    
    @staticmethod
    def imprt(uu, s):
        """!Parse JSON serialization from queue store.

        @see `QueueItem.deserialize`
        """
        o = json.loads(s)
        return QueueItem.deserialize_for(uu, o)


    def export(self):
        """!Generate JSON serialization for storage in queue store.

        @see `QueueItem.serialize`
        """
        return json.dumps(self.serialize())


    def add_event(self, v):
        """!Add an error state string to the event trace.

        @param Error string to store.
        @exception ValueError Invalid string value.
        """
        if not isinstance(v, str):
            raise ValueError('event must be string')
        self.ev.append('{} {}'.format(datetime.datetime.now(datetime.timezone.utc), v))
