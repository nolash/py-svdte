import os
import urllib.request
import urllib.parse
import json
import logging

from svdte import version_string
from svdte.registry import DTEValue

logg = logging.getLogger('submitter')


class Submitter:

    auth_path = 'seguridad/auth'
    submit_path = 'fesv/recepciondte'
    query_path = 'fesv/recepcion/consultadte'

    def __init__(self, ctx, env=DTEValue.ENV_TEST):
        self.ctx = ctx
        self.host = self.ctx.get_cfg('SUBMIT_HOST')
        handler = urllib.request.HTTPSHandler(debuglevel=1)
        self.opener = urllib.request.build_opener(handler)
        self.env = env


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
        url = urllib.parse.urlunparse(('https', self.host, self.auth_path, None, None, None,))
        logg.debug('auth url' + url)
        if pw == None:
            pw = self.ctx.get_cfg('SUBMIT_PASSPHRASE')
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


    def get(self, uu, typ, nit, pw=None):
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


    def put_signed(self, dte, signedblob, pw_pk=None, pw_submit=None, submit_id=0):
        if pw_pk == None:
            pw_pk = self.ctx.get_cfg('SIGN_PASSPHRASE')
        if pw_submit == None:
            pw_submit = self.ctx.get_cfg('SUBMIT_PASSPHRASE')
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
            token = self.auth(pw=pw_submit)
            r = self.__req_json_with_token(url, s, token)
        if r == None:
            return None
        logg.info('received: ' + str(r))
        return r['selloRecibido']
