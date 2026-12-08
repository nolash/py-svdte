import logging
import urllib.request
import urllib.parse
import json

from svdte import version_string

logg = logging.getLogger('sign')


class SVFEApiSigner:

    def __init__(self, ctx, host, port, ssl=False, path='firmardocumento/'):
        self.ctx = ctx
        self.netloc = '{}:{}'.format(host, str(port))
        self.scheme = 'http'
        if ssl:
            self.scheme += 's'
        self.path = path
        handler = None
        if ssl:
            handler = urllib.request.HTTPSHandler(debuglevel=1)
        else:
            handler = urllib.request.HTTPHandler(debuglevel=1)
        self.opener = urllib.request.build_opener(handler)


    def sign(self, dte, pw=None):
        if pw == None:
            pw = self.ctx.get_cfg('SIGN_PASSPHRASE')
        if dte.sign != None:
            raise AttributeError('already signed')
        o = {
                'activo': "True",
                'nit': self.ctx.nit(),
                'passwordPri': pw,
                'dteJson': dte.serialize(),
                }
        s = json.dumps(o)
        url = urllib.parse.urlunsplit((self.scheme, self.netloc, self.path, None, None,))
        ua = urllib.request.Request(url, data=s.encode('utf-8'), method='POST')
        ua.add_header('Content-Type', 'application/json')
        ua.add_header('User-Agent', 'py-svdte v' + version_string())
        rs = self.opener.open(ua)
        if rs.status != 200:
            return False
        r = json.load(rs)
        if r['status'] != 'OK':
            return False
        return r['body']
