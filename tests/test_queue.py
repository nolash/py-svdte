import unittest
import tempfile
import shutil
import logging
import uuid
import os

from svdte.queue import ProcessingQueue, QueueItem
from svdte.dte import DTE
from svdte.entity import TaxEntity, SelfEntity
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValue
from svdte.ident import Ident
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.tax import Tax
from svdte.config import load_config
from svdte.ctrl import Ctrl
from svdte.store import Store, StoreType
from svdte.context import Context
from svdte.error import QueueBlockError
from svdte.testutil import dte_mock, MockSubmitter, MockFailSubmitter, MockCounterCallback, MockSigner, MockFailSigner, MockAux, SVDTETestFull, MockFailCallback

logging.basicConfig(level=logging.DEBUG)
logg = logging.getLogger()


def check_signature_callback(item, dte, state_name, extra=None):
    if state_name != 'SIGN':
        return True
    v = dte.get_seal()
    if v != None:
        raise ValueError('have seal')
    v = dte.get_sign()
    if v == None:
        raise ValueError('missing signature')
    logg.debug('check submit have sig: {}'.format(v))
    return True


def check_submit_callback(item, dte, state_name, extra=None):
    if state_name != 'SUBMIT':
        return True
    v = dte.get_sign()
    if v == None:
        raise ValueError('missing signature')
    v = dte.get_seal()
    if v == None:
        raise ValueError('missing seal')
    logg.debug('check submit have seal: {}'.format(v))
    return True


class TestQueue(SVDTETestFull, unittest.TestCase):

    def test_queue_new(self):
        signer = MockSigner()
        q = ProcessingQueue(self.cfg, self.store, signer)
        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)

        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        item = q.start(uu, ctrl)


    def test_queue_custom(self):
        signer = MockSigner()
        foo = MockAux('foo')
        bar = MockAux('bar')
        q = ProcessingQueue(self.cfg, self.store, signer, aux=[foo, bar], trace=True)
        self.assertEqual(q.states.name(4), 'FOO')
       

    def test_queue_callbacks(self):
        ctx = Context(self.emitter, cfg=self.cfg)
        cb_foo = MockCounterCallback('foo')
        cb_bar = MockCounterCallback('bar', match_state=['SUBMIT'])
        o = dte_mock(ctx, DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)

        signer = MockSigner()
        submitter = MockSubmitter(self.ctx)
        foo = MockAux('foo')
        bar = MockAux('bar')
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter, aux=[foo, bar], trace=True)
        q.add_callback(cb_foo.callback)
        q.add_callback(cb_bar.callback)
        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        q.start(uu, ctrl)
        self.assertEqual(cb_foo.count, 2)
        self.assertEqual(cb_bar.count, 1)


    def test_queue_submit(self):
        signer = MockSigner()
        submitter = MockSubmitter(self.ctx)
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)

        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        q.start(uu, ctrl)


    def test_queue_signfail(self):
        signer = MockSigner()
        submitter = MockFailSubmitter()
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)

        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        q.start(uu, ctrl)


    def test_queue_submitfail(self):
        signer = MockFailSigner()
        submitter = MockSubmitter(self.ctx)
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)

        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        q.start(uu, ctrl)


    def test_queue_resume(self):
        signer = MockFailSigner()
        submitter = MockSubmitter(self.ctx)
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)
        uu = o.get_uu()

        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        q.start(uu, ctrl)

        submitter = MockSubmitter(self.ctx)
        signer = MockSigner()
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        q.resume(uu, ctrl)


    def test_queue_evolution(self):
        signer = MockSigner()
        submitter = MockSubmitter(self.ctx)
        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        q.add_callback(check_signature_callback)
        q.add_callback(check_submit_callback)

        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)
        uu = o.get_uu()

        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        q.start(uu, ctrl)


    def test_queue_callback_partial(self):
        signer = MockSigner()
        submitter = MockSubmitter(self.ctx)
        cb_foo = MockCounterCallback('foo')
        cb_bar = MockCounterCallback('bar')
        cb_baz = MockFailCallback('baz')

        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        q.add_callback(cb_foo.callback)
        q.add_callback(cb_bar.callback)
        q.add_callback(cb_baz.callback)

        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)
        uu = o.get_uu()

        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        q.start(uu, ctrl)
        q.resume(uu, ctrl)

        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        q.add_callback(cb_foo.callback)
        q.add_callback(cb_bar.callback)
        q.add_callback(cb_baz.callback)
        q.resume(uu, ctrl)

        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        q.add_callback(cb_foo.callback)
        q.add_callback(cb_bar.callback)
        cb_xyzzy = MockCounterCallback('xyzzy')
        q.add_callback(cb_xyzzy.callback)
        q.resume(uu, ctrl)

        self.assertEqual(cb_foo.count, 2) 
        self.assertEqual(cb_bar.count, 2) 
        self.assertEqual(cb_baz.count, 3) 
        self.assertEqual(cb_xyzzy.count, 2) 


    def test_queue_callback_block(self):
        signer = MockSigner()
        submitter = MockSubmitter(self.ctx)
        cb_foo = MockFailCallback('foo', hard=True)

        q = ProcessingQueue(self.cfg, self.store, signer, submitter=submitter)
        q.add_callback(cb_foo.callback)

        o = dte_mock(self.ctx, typ=DTEValue.DOC_CCFE)
        o.export()
        self.store.put_dte(o)
        uu = o.get_uu()

        k = q.add_dte(o)
        ctrl = o.get_ctrl()
        uu = o.get_uu()
        q.start(uu, ctrl)
        with self.assertRaises(QueueBlockError):
            q.resume(uu, ctrl)


if __name__ == '__main__':
    unittest.main()
