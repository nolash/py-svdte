"""!Lifecycle handling of DTE creation, signing, submission and notification.
"""
import json
import logging
import datetime

from shep.store.file import SimpleFileStoreFactory
from shep.persist import PersistedState

from svdte.dte import DTE
from svdte.store import dte_key
from svdte.error import QueueSequenceError

logg = logging.getLogger('queue')


## @private
def is_queue_name(s):
    return isinstance(s, str)

# TODO: general, move paths to cfg
class ProcessingQueue:
    """!Handles processing states of all DTE assets to be post-processed after creation.

    DTE assets are not handed to the processing queue directly, but fetched by an active `svdte.store.Store` instance using a unique identifier for the DTE.

    Only DTE assets with the same emitter as in the provided context (configuration) will be processed.

    The discrete processing steps to be executed in the queue are:

    * **sign** - Sign the DTE with the signer.
    * **prercpt** - Send a notificiation/receipt to one or more interested parties of the signed DTE.
    * **submit** - Submit the DTE to the tax authority.
    * **postrcpt** - Send a notificiation/receipt to one or more interested parties of the signed and submitted DTE.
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
    def __init__(self, cfg, store, signer, submitter=None, factory=None, trace=False, aux_states=[]):
        if cfg.get('QUEUE_TYPE').casefold() != 'fs':
            raise NotImplementedError('Only filesystem store is supported')
        path = cfg.get('QUEUE_BASE')
        self.factory = None
        if factory == None:
            self.factory = SimpleFileStoreFactory(path).add
        else:
            self.factory = store_factory(path)
        c = 8 + len(aux_states)
        self.states = PersistedState(self.factory, c, event_callback=self.__apply_event)
        self.states.add('sign')
        self.states.add('submit')
        for v in aux_states:
            if not is_queue_name(v):
                raise ValueError('invalid queue name: {}'.format(v))
            self.states.add(v)
        self.states.add('done')
        self.states.add('defer')
        self.states.add('retry')
        self.states.add('block')
        self.states.add('callback')
        for k in ['sign', 'submit'] + aux_states:
            v = getattr(self.states, k.upper())
            k = k.casefold()
            self.states.alias('fail' + k, self.states.DEFER | v)
            self.states.alias('retry' + k, self.states.RETRY | v)
            self.states.alias('block' + k, self.states.BLOCK | v)
            self.states.alias('callback' + k, self.states.CALLBACK | v)
        self.states.sync()
        self.trace = trace
        self.cfg = cfg
        self.cur = None
        self.signer = signer
        self.submitter = submitter
        self.callbacks = []
        self.store = store
        logg.debug('processing queue in ' + path)


    def add_callback(self, callback, label=None):
        if label == None:
            label = str(callback)
        self.callbacks.append(callback)
        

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
        

    def start(self, uu, extra=None):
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
        item = QueueItem(uu, callback_count=len(self.callbacks))
        v = item.export()
        self.states.put(uu, v)
        self.cur = item
        self.states.next(uu)
        self.__run(dte, extra=extra)
        #self.__sign(item, dte, extra=extra)


    def resume(self, uu, extra=None):
        """!Continue processing a queue item.

        Will not retrieve a DTE asset not previously queued.

        @param uu The "Código de Generación" for the DTE asset to continue processing.
        @exception AttributeError Queue item is an invalid state and manual intervention is needed
        @return False if already completed.
        """
        dte = self.store.get_dte(uu)
        self.__run(dte, extra=extra)
        

    def __run(self, dte, extra=None):
        uu = dte.get_uu()
        k = self.states.state(uu)
        v = self.states.match(k)

        if k == self.states.DONE:
            return False
        if 'BLOCK' in v[1]:
            raise QueueBlockError(uu)

        s = self.states.get(uu)
        o = QueueItem.imprt(uu, s)

        while True:
            if 'BLOCK' in v[1]:
                raise QueueBlockError(uu)

            if k & self.states.DEFER:
                k = self.states.change(uu, self.states.RETRY, self.states.DEFER)
                self.states.sync()

            fn = None
            if k & self.states.CALLBACK:
                fn = self.__callback
            elif k & self.states.SIGN:
                fn = self.__sign
            elif k & self.states.SUBMIT:
                fn = self.__submit
            else:
                fn = self.__aux
            r = fn(o, dte, extra=extra)
            if r == False:
                break

            k = self.states.state(uu)
            if k & self.states.RETRY:
                self.states.unset(uu, self.states.RETRY)
            if k & self.states.CALLBACK:
                self.states.unset(uu, self.states.CALLBACK)
            k = self.states.next(uu)
            self.states.sync()

            if k == self.states.DONE:
                return True

    def __sign(self, item, dte, extra=None):
        k = item.get_uu()
        v = self.signer.sign(dte)
        if v == None:
            self.states.move(k, self.states.FAILSIGN)
            self.states.sync()
            return False
        else:
            dte.set_sign(v)
            self.store.put_dte(dte, exist_ok=True)
            r = item.export()
            logg.debug('after sign export {}'.format(r))
            self.states.replace(k, r)
            self.states.move(k, self.states.CALLBACKSIGN)
            self.states.sync()


    def __callback(self, item, dte, extra=None):
        uu = item.get_uu()
        st = self.states.state(uu)
        if not self.states.match(st, self.states.CALLBACK):
            raise QueueSequenceError(uu)
        v = 1
        while True:
            if self.states.match(st, v):
                break
            v <<= 1
        s = self.states.name(v)
        while True:
            i = item.callback_lock()
            if i == -1:
                break
            fn = self.callbacks[i]
            if not fn(item, dte, s, extra=extra):
                return False
            item.callback_release()


    def __submit(self, item, dte, extra=None):
        if self.submitter == None:
            return False
        k = item.get_uu()
        pw = self.cfg.get('SUBMIT_PASSPHRASE')
        sig = dte.get_sign()
        v = self.submitter.put_signed(dte, sig, pw=pw)
        if v == None:
            self.states.move(k, self.states.FAILSUBMIT)
            self.states.sync()
            return False
        else:
            dte.set_seal(v)
            self.store.put_dte(dte, exist_ok=True)
            r = item.export()
            logg.debug('after submit export {}'.format(r))
            self.states.replace(k, r)
            self.states.move(k, self.states.CALLBACKSUBMIT)
            self.states.sync()
        #return self.__callback(item, dte, 'submit', extra=extra)


    def __aux(self, item, dte, extra=None):
        return True


class QueueItem:
    """!Encapsulation of a DTE asset to be put into the queue.

    Keeps track of retry times, intermediary representations, notification handling and event tracing.

    @param uu The "Código de Generación" for the DTE asset this queue item wraps.
    """

    ## Minimum millisecond delay to retry processing step when interrupted.
    initial_backoff_ms = 500
    ## Maximum millisecond delay between retries.
    max_backoff_ms = 60000

    def __init__(self, uu, callback_count=0):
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
        self.__callback_count = callback_count
        self.__callback_step = 0
        self.__callback_busy = False
        #self.set_sign = self.dte.set_sign
        #self.set_submit = self.dte.set_seal


    def get_uu(self):
        """!Getter for the "Código de Generación".

        @return "Código de Generación" as uuid string.
        """
        return self.k


    def callback_lock(self):
        """!Called by `ProcessingQueue` before execution of a callback.

        Returns the index of the step being executed, or -1 if no further steps exist.
       
        The returned value is use to select the callback to execute.

        @return callback integer index to execute.
        """
        if not self.__callback_busy:
            if self.__callback_count == self.__callback_step:
                self.__callback_step = 0
                self.__callback_busy = False
                return -1
            self.__callback_busy = True
        else:
            logg.debug('lock on callback busy, retry')
        return self.__callback_step


    def callback_release(self):
        """!Called by `ProcessingQueue` after successful execution of a callback.

        @return True if callback step was locked, False if not,
        """
        if self.__callback_step == -1:
            return False
        self.__callback_step += 1
        self.__callback_busy = False
        return True
    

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
