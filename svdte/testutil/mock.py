import uuid
import os
import logging
import json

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

    def sign(self, dte, pw=None):
        return None


class MockSubmitter(SubmitterBase):

    def __init__(self, ctx, env=DTEValue.ENV_TEST, store=None):
        super(MockSubmitter, self).__init__(ctx, env=env, store=store)
        self.v = {}
        self.idx = {}


    def put_signed(self, dte, signed_blob, pw=None, submit_id=0):
        v = str(uuid.uuid4())
        k = dte.get_uu()
        self.v[k] = v
        return v


    def auth(self, pw=None):
        return '1'


class MockFailSubmitter:

    def put_signed(self, dte, signed_blob, pw=None, submit_id=0):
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
