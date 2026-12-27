"""!Lifecycle handling of DTE creation, signing, submission and notification.
"""
import json
import logging
import datetime

from shep.store.file import SimpleFileStoreFactory
from shep.persist import PersistedState

from svdte.dte import DTE
from svdte.store import dte_key_for, dte_key_from_parts
from svdte.error import QueueSequenceError, QueueBlockError
from svdte.registry import DTEValue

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
    * **submit** - Submit the DTE to the tax authority.
    * **aux** - Any additional custom steps to be completed provided by the library user.
    * **done** - All processing steps have been completed.

    During processing, each state may be or'd together with a state modifier, if processing initially failed. Theres error states are:

    * **defer** - Step failed and is temporarily halted. By default no intervention is needed.
    * **retry** - A previously halted step is being retried.
    * **block** - Critical error, manual intervention needed.
    * **callback** - Processing per-item callback stack.

    After successful processing step, the queue item will proceed to carry the state of the next step immediately. For example, when `sign` has been successfully completed, the item state will be `submit`. There is no separate state modifier for before, during and after processing a step for the first time.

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
    def __init__(self, cfg, store, signer, submitter=None, factory=None, trace=False, aux=[]):
        if cfg.get('QUEUE_TYPE').casefold() != 'fs':
            raise NotImplementedError('Only filesystem store is supported')
        path = cfg.get('QUEUE_BASE')
        self.factory = None
        if factory == None:
            self.factory = SimpleFileStoreFactory(path).add
        else:
            self.factory = store_factory(path)
        c = 8 + len(aux)
        self.states = PersistedState(self.factory, c, event_callback=self.__apply_event)
        self.states.add('sign')
        self.states.add('submit')
        self.auxes = {}
        for v in aux:
            k = v.state_name()
            if not is_queue_name(k):
                raise ValueError('invalid queue name: {}'.format(k))
            self.states.add(k)
            self.auxes[k] = v
        self.states.add('done')
        self.states.add('defer')
        self.states.add('retry')
        self.states.add('block')
        self.states.add('callback')
        for k in ['sign', 'submit'] + list(self.auxes.keys()):
            v = getattr(self.states, k.upper())
            k = k.casefold()
            self.states.alias('defer' + k, self.states.DEFER | v)
            self.states.alias('retry' + k, self.states.RETRY | v)
            self.states.alias('block' + k, self.states.BLOCK | v)
            self.states.alias('callback' + k, self.states.CALLBACK | v)
            self.states.alias('callbackdefer' + k, self.states.CALLBACK | self.states.DEFER | v)
            self.states.alias('callbackblock' + k, self.states.CALLBACK | self.states.BLOCK | v)
            self.states.alias('callbackretry' + k, self.states.CALLBACK | self.states.RETRY | v)
        self.states.sync()
        self.trace = trace
        self.cfg = cfg
        self.cur = None
        self.signer = signer
        self.submitter = submitter
        self.callbacks = []
        self.store = store
        logg.debug('processing queue in ' + path)


    def add_callback(self, callback):
        """!Add a callback function to be called after every state execution.

        The signature of the callback function must be:
            
            callback(item, dte, state, extra=None)

        * item is the `QueueItem` callback is being called on.
        * dte is the `svdte.dte.DTE` bound to the `QueueItem`.
        * state is the textual name of the state having been processed.
        * extra is the application-defined custom parameter passed through the whole queue sequence.

        A callback should return `False` to signal insufficient execution, which will cause the callback to be retried with exponential backoff, like any other state. If `True` is returned, the queue will continue to the next callback, or the next state if there are no callbacks remaining.
        
        Exceptions thrown by callbacks will be caught, and the queue will be set in a **BLOCK** state, whereupon manual intervention will be needed. Use with care!

        This method will not detect duplicates nor check the function in any way prior to executing it in the queue.

        @param callback function to register
        """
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
      

    def __add(self, k, extra=None):
        """!
        """
        dte = self.store.get_dte(k)
        k = k[1:] 
        k = k.hex()
        item = QueueItem(k, callback_count=len(self.callbacks), extra=extra)
        v = item.export()
        self.states.put(k, v)
        logg.debug('queue insert {}'.format(k))
        return k


    def add_dte(self, dte, extra=None):
        k = dte_key_for(dte)
        return self.__add(k, extra=extra)


    def start(self, uu, ctrl, env=DTEValue.ENV_TEST, extra=None):
        """!Start processing of a queue item.

        The DTE asset matching the identifier will be retrieved from the store. 

        This method blocks until processing has been completed or interrupted. To continue processing an interrupted queue item, `ProcessingQueue.resume` should be used instead.

        @param uu The "Código de Generación" for the DTE asset to retrieve.
        @exception FileNotFoundError No match in store for the DTE identifier.
        @exception FileExistsError DTE is already in queue.
        """
        #ctrl = from_ctrl_str(ctrl)
        k = dte_key_from_parts(uu, ctrl, env=env)
        dte = self.store.get_dte(k)
        k = k[1:]
        k = k.hex()
        v = self.states.get(k)
        if v == None:
            raise FileNotFoundError(k.hex())
        ctrl = dte.get_ctrl()
        o = QueueItem.imprt(k, ctrl, v)
        if self.states.state(k) == self.states.NEW:
            self.states.next(k)
        self.__run(dte, extra=extra)


    def resume(self, uu, ctrl, env=DTEValue.ENV_TEST, extra=None):
        """!Continue processing a queue item.

        Will not retrieve a DTE asset not previously queued.

        @param uu The "Código de Generación" for the DTE asset to continue processing.
        @exception AttributeError Queue item is an invalid state and manual intervention is needed
        @return False if already completed.
        """
        k = dte_key_from_parts(uu, ctrl, env=env)
        dte = self.store.get_dte(k)
        self.__run(dte, extra=extra)
        

    def __run(self, dte, extra=None):
        uu = dte.get_uu()
        kq = dte_key_for(dte)
        kq = kq[1:]
        kq = kq.hex()
        k = self.states.state(kq)
        v = self.states.match(k)

        if k == self.states.DONE:
            return False
        if 'BLOCK' in v[1]:
            raise QueueBlockError(kq)

        s = self.states.get(kq)
        ctrl = dte.get_ctrl()
        uu = dte.get_uu()
        o = QueueItem.imprt(uu, ctrl, s)

        while True:
            if 'BLOCK' in v[1]:
                raise QueueBlockError(kq)

            if k & self.states.DEFER:
                k = self.states.change(kq, self.states.RETRY, self.states.DEFER)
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
            r = False
            try:
                r = fn(o, dte, extra=extra)
            except Exception as e:
                logg.error('entering blocked state after callback exception: {}'.format(e))
                #self.states.unset(uu, self.states.DEFER)
                #self.states.unset(uu, self.states.CALLBACK)
                #self.states.unset(uu, self.states.RETRY)
                self.states.change(kq, self.states.BLOCK, self.states.DEFER | self.states.CALLBACK | self.states.RETRY)
                self.states.sync()

            if r == False:
                break

            k = self.states.state(kq)
            if k & self.states.RETRY:
                k = self.states.unset(kq, self.states.RETRY)
            if self.states.is_pure(k):
                k = self.states.next(kq)
            self.states.sync()

            if k == self.states.DONE:
                return True


    def __sign(self, item, dte, extra=None):
        k = dte_key_for(dte)
        k = k[1:]
        k = k.hex()
        v = self.signer.sign(dte)
        if v == None:
            self.states.move(k, self.states.DEFERSIGN)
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
        k = dte_key_for(dte)
        k = k[1:]
        k = k.hex()
        # TODO: shep should have a better way of doing this
        st = self.states.state(k)
        v = 1
        while True:
            if st & v:
                break
            v <<= 1
        s = self.states.name(v)
        while True:
            i = item.callback_lock()
            if i == -1:
                break
            fn = self.callbacks[i]
            r = fn(item, dte, s, extra=extra)
            if not r:
                self.states.change(k, self.states.DEFER, self.states.RETRY)
                return False
            item.callback_release()
            r = item.export()
            self.states.replace(k, r)
        self.states.unset(k, self.states.CALLBACK)
        self.states.sync()


    def __submit(self, item, dte, extra=None):
        if self.submitter == None:
            return False
        k = dte_key_for(dte)
        k = k[1:]
        k = k.hex()
        pw = self.cfg.get('SUBMIT_PASSPHRASE')
        sig = dte.get_sign()
        v = self.submitter.put_signed(dte, sig, pw=pw)
        if v == None:
            self.states.move(k, self.states.DEFERSUBMIT)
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

    def __init__(self, k, callback_count=0, callback_step=0, extra=None):
        self.k = k 
        self.eml = None
        self.ev = []
        self.sign = None
        self.seal = None
        self.dtnext = None
        self.extra = extra
        self.fails = 0
        self.submission_id = None
        self.__callback_count = callback_count
        self.__callback_step = callback_step
        self.__callback_busy = False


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
    def deserialize_for(uu, ctrl, o):
        """!Instantiates a `QueueItem` from the serialized record in the queue store.

        @param uu The "Código de Generación" for the DTE asset this queue item (the key in the queue store).
        @param o The serialized `QueueItem` object to connect to the `uu` (the value in the queue store).
        """
        r = QueueItem(uu, callback_count=o['callback_count'], callback_step=o['callback_step'], extra=o['extra'])
        r.eml = o['rcpt_email']
        for v in o['trace']:
            r.append(self.ev, v)
        return r


    def serialize(self):
        """!Serialize queueitem to dict for storage in the queue store.

        @return The `QueueItem` as dict.
        """
        o = {
                'rcpt_email': self.eml,
                'submission_id': self.submission_id,
                'last_error': self.get_last_err(),
                'trace': self.ev,
                'extra': self.extra,
                'callback_count': self.__callback_count,
                'callback_step': self.__callback_step,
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
    def imprt(uu, ctrl, s):
        """!Parse JSON serialization from queue store.

        @see `QueueItem.deserialize`
        """
        o = json.loads(s)
        return QueueItem.deserialize_for(uu, ctrl, o)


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


    def __repr__(self):
        return 'queueitem {} {}'.format(self.get_uu(), self.__callback_count)
