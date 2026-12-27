"""!Client for submitting DTE assets to the tax authority.
"""
import re
import os
import urllib.request
import urllib.parse
import json
import logging

from svdte import version_string
from svdte.registry import DTEValue, DTECat

logg = logging.getLogger('submitter')


STOREKEY = b'\x04'

def submit_key_for(dte):
    o = dte.get_emitter()
    v = dte.get(DTECat.ENV)
    k = int(v).to_bytes(1)
    k += o.get_submit_domain()
    return STOREKEY + k


re_seal_tail = r'[A-Z0-9]{4}'
def parse_seal(s):
    if len(s) != 40:
        raise ValueError('invalid seal length')
    c = 0
    year = int(s[c:c+4])
    c += 4
    z = bytes.fromhex(s[c:c+32])
    c += 32
    tail = s[c:]
    if not re.match(re_seal_tail, tail):
        raise ValueError('invalid seal tail')
    return (year, z, tail,)


class SubmitterBase:

    def __init__(self, ctx, env=DTEValue.ENV_TEST, store=None):
        self.ctx = ctx
        self.env = env
        self.submit_id = 0
        self.store = store


    def next_submit_id(self, dte):
        if self.store == None:
            self.submit_id += 1
            return self.submit_id
        k = submit_key_for(dte)
        try:
            v = self.store.get(k)
            self.submit_id = int.from_bytes(v, byteorder='big')
        except FileNotFoundError:
            pass
        self.submit_id += 1
        self.store.put(k, self.submit_id.to_bytes(8, byteorder='big'), exist_ok=True)
        return self.submit_id


    def put_signed(self, dte, signedblob, pw=None, submit_id=None):
        raise NotImplementedError()


    def auth(self, pw=None):
        raise NotImplementedError()


class Submitter(SubmitterBase):
    """!A resuable submission object.

    @param ctx `svdte.context.Context` holding the emitter submitting the DTE.
    @param env Whether to target "prod" (`svdte.registry.DTEValue.ENV_PROD`) or "test" (`svdte.registry.DTEValue.ENV_TEST`) environment remotely. It is "test" by default.
    """

    ## Auth API endpoint
    auth_path = 'seguridad/auth'
    ## Submission API endpoint
    submit_path = 'fesv/recepciondte'
    ## Query API endpoint
    query_path = 'fesv/recepcion/consultadte'

    def __init__(self, ctx, env=DTEValue.ENV_TEST, store=None):
        super(Submitter, self).__init__(ctx, env=env, store=store)
        self.host = self.ctx.get_cfg('SUBMIT_HOST')
        handler = urllib.request.HTTPSHandler(debuglevel=1)
        self.opener = urllib.request.build_opener(handler)
        self.__sync()


    def __check_token(self, host):
        s = self.ctx.get_rundir()
        fp = os.path.join(s, '.token-' + self.host)
        try:
            f = open(fp, 'r')
        except FileNotFoundError:
            return None
        logg.info('found existing token for {}'.format(self.host))
        r = f.read()
        f.close()
        return r


    def __save_token(self, token):
        s = self.ctx.get_rundir()
        fp = os.path.join(s, '.token-' + self.host)
        f = open(fp, 'w')
        f.write(token)
        f.close()
        return token


    def auth(self, pw=None):
        """!Authenticate with the API.

        Successful authentication yields a JWT bearer token.

        @param pw passphrase for the signer service. If not set, `SUBMIT_PASSPHRASE` from the configuration will be used.
        @return The JWT auth token payload (a 3 part base64url-encoded value). Or False if authentication does not succeed.
        """
        if pw == None:
            pw = self.ctx.get_cfg('SUBMIT_PASSPHRASE')
        url = urllib.parse.urlunparse(('https', self.host, self.auth_path, None, None, None,))
        logg.debug('auth url' + url)
        param = urllib.parse.urlencode({
            'user': self.ctx.nit(),
            'pwd': pw,
            })
        logg.debug('params {}'.format(param))
        ua = urllib.request.Request(url, data=param.encode('utf-8'), method='POST')
        ua.add_header('Content-Type', 'application/x-www-form-urlencoded')
        ua.add_header('User-Agent', 'py-svdte v' + version_string())
        #r = urllib.request.urlopen(ua)
        r = self.opener.open(ua)
        if r.status != 200:
            return False
        o = json.load(r)
        if o['status'] != 'OK':
            return False
        r = o['body']['token']
        return self.__save_token(r)


    def __req_json_with_token(self, url, data, token):
        s = json.dumps(data)
        logg.debug('sending data {}'.format(s))
        ua = urllib.request.Request(url, data=s.encode('utf-8'), method='POST')
        ua.add_header('Content-Type', 'application/json')
        ua.add_header('User-Agent', 'py-svdte v' + version_string())
        ua.add_header('Authorization', token)
        r = None
        try:
            #r = urllib.request.urlopen(ua)
            r = self.opener.open(ua)
        except urllib.error.HTTPError as e:
            try:
                v = json.load(e)
                logg.info('request fail {}: {}'.format(e, v))
            except Exception:
                logg.info('request fail {} (no data)'.format())
            return None
        logg.debug('status {}'.format(r.status))
        if r.status < 200 or r.status > 299:
            return None
        return json.load(r)


    def __sync(self):
        if self.store == None:
            return


    def get(self, uu, typ, nit, pw=None):
        """!Retrieve "seal" for already submitted DTE asset.

        Endpoint requires uuid, document type and NIT.

        Data can be looked up for any emitter.

        @param uu "Código de Generación" for the submitted DTE asset.
        @param typ Document type, `svdte.dte.DTEValue` of type `svdte.dte.DTECat.DOC`.
        @param nit Tax number of emitter.
        @param pw passphrase for the signer service. If not set, `SUBMIT_PASSPHRASE` from the configuration will be used.
        @return The "seal" payload. Of None if query fails.
        @see `Submitter.put_signed`
        """

        token = self.__check_token(self.host)
        if token == None:
            token = self.auth(pw=pw)
        url = urllib.parse.urlunparse(('https', self.host, self.query_path, None, None, None,))
        logg.debug('query url' + url)
        s = {
                'nitEmisor': nit,
                'tdte': typ.value[1],
                'codigoGeneracion': uu,
                }
        r = self.__req_json_with_token(url, s, token)
        if r == None:
            token = self.auth(pw=pw)
            r = self.__req_json_with_token(url, s, token)
        if r == None:
            return None
        logg.info('received: ' + str(r))
        return r['selloRecibido']


    def put_signed(self, dte, signedblob, pw=None, submit_id=None):
        """!Submit a signed DTE asset.

        Successful authentication yields a JWT bearer token.

        @param dte DTE asset to submit.
        @param signedblob A signed JWT content and signature bundle as returned by a `svdte.sign.Signer` implementation.
        @param pw passphrase for the signer service. If not set, `SUBMIT_PASSPHRASE` from the configuration will be used.
        @param submit_id A client-defined numeric value for the submission. Must be unique for every submission.
        @return The JWT auth token payload (a 3 part base64url-encoded value). Or False if authentication does not succeed.
        """
        if submit_id == None:
            submit_id = self.next_submit_id(dte)

        token = self.__check_token(self.host)
        if token == None:
            token = self.auth(pw=pw)
        url = urllib.parse.urlunparse(('https', self.host, self.submit_path, None, None, None,))
    
        typ = dte.get_type()
        s = {
                'ambiente': self.env.value[1],
                'idEnvio': submit_id,
                'version': dte.get_version(),
                'tipoDte': typ.value[1],
                'documento': signedblob,
                'codigoGeneracion': dte.get_uu(),
                }
        r = self.__req_json_with_token(url, s, token)
        if r == None:
            token = self.auth(pw=pw)
            r = self.__req_json_with_token(url, s, token)
        if r == None:
            return None
        logg.info('received: ' + str(r))
        return r['selloRecibido']

