import uuid
import os
import logging
import json
import random
import datetime

from svdte import tz
from svdte.registry import DTEValue
from svdte.submit import SubmitterBase
from svdte.util import b64urlenc

logg = logging.getLogger('testutil.mock')


class MockSigner:

    def __init__(self, store=None):
        self.v = {}
        self.store = store


    def sign(self, dte, pw=None):
        r = []
        sig = os.urandom(256)
        head = {'alg': 'RS512'}
        s = json.dumps(head)
        v = b64urlenc(s)
        r.append(v)

        s = dte.export()
        v = b64urlenc(s)
        r.append(v)

        b = os.urandom(256)
        v = b64urlenc(b)
        r.append(v)

        r = '.'.join(r)
        k = dte.get_uu()
        self.v[k] = r
        return r


class MockFailSigner:

    def __init__(self, hard=False):
        self.hard = hard


    def sign(self, dte, pw=None):
        if self.hard:
            raise ValueError('signer always fails')
        logg.info('failsigner {}'.format(dte))
        return None


class MockSubmitter(SubmitterBase):

    def __init__(self, ctx, env=DTEValue.ENV_TEST, store=None):
        super(MockSubmitter, self).__init__(ctx, env=env, store=store)
        self.v = {}
        self.idx = {}


    def put_signed(self, dte, signed_blob, pw=None, submit_id=0):
        v = datetime.datetime.now(tz).year
        r = str(v)
        v = os.urandom(16)
        v = v.hex()
        v = v.upper()
        r += v
        tail = ''
        for i in range(4):
            c = random.randint(0, 35)
            if c > 9:
                c += 7
            r += chr(c + 48) 

        k = dte.get_uu()
        self.v[k] = r
        logg.debug('seal {} -> {}'.format(k, r))
        return r


    def auth(self, pw=None):
        return '1'


class MockFailSubmitter:

    def __init__(self, hard=False):
        self.hard = hard


    def put_signed(self, dte, signed_blob, pw=None, submit_id=0):
        if self.hard:
            raise ValueError('submitter always fails')
        logg.info('failsubmitter {}'.format(dte))
        return None


class MockFailCallback:

    def __init__(self, label, hard=False):
        self.label = label
        self.hard = hard
        self.count = 0


    def callback(self, item, dte, state_name, extra=None):
        self.count += 1
        if self.hard:
            raise ValueError('callback "{}" always fails'.format(self.label))
        logg.info('failcallback {} {}'.format(self.label, dte))
        return None


class MockCounterCallback:

    def __init__(self, label, match_state=None):
        self.count = 0
        self.last_item = None
        self.label = label
        self.match_state = match_state


    def callback(self, item, dte, state_name, extra=None):
        if self.match_state != None:
            if state_name not in self.match_state:
                return True
        self.count += 1
        logg.debug('callback {} - {}: {} {}'.format(self.label, self.count, item, state_name))
        return True


    def __str__(self):
        return self.label


class MockAux:

    def __init__(self, name):
        self.name = name


    def state_name(self):
        return self.name
