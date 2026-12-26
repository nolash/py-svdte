"""!Client interface to obtain digital signature on a DTE asset.
"""
import logging
import urllib.request
import urllib.parse
import json

from svdte import version_string
from svdte.util import b64urldec

logg = logging.getLogger('sign')


def parse_sig(blob):
    v = blob.split('.')
    if len(v) != 3:
        raise ValueError('invalid blob')
    head = b64urldec(v[0])
    o = json.loads(head)
    r = o.get('alg')
    if r == None:
        raise ValueError('expected algo')
    if r != 'RS512':
        raise AttributeError('invalid algo: {}'.format(r))

    dte = b64urldec(v[1])
    dte = json.loads(dte)
    sig  = b64urldec(v[2])
    if len(sig) != 256:
        raise ValueError('invalid signature length')
    return (head, dte, sig,)


class Signer:
    """!Signer interface.

    Produces JWT bundles ready for submission to tax authority.
    """

    def sign(self, dte, pw=None):
        """!Request signature on the DTE.

        @param dte DTE asset to sign.
        @param pw passphrase for the signer service. If not set, `SIGN_PASSPHRASE` from the configuration will be used.
        @raise AttributeError Signature already exists.
        @return The JWT content and signature bundle payload (a 3-part base64url-encoded value), ready for submission. Or False if signing does not succeed.
        """
        raise NotImplementedError()

class SVFEApiSigner(Signer):
    """!Interface for the semi-official java-based svfe-api-signer or derivatives.

    The signer must contain a private key matching the tax number of the emitter.

    Can be reused for any number of DTEs for any emitter who the signer has a prviate key for.

    @param ctx `svdte.context.Context` holding the emitter signing the DTE.
    @param host Host or IP address of the signer service.
    @param port Port of the signer service.
    @param ssl If true, use SSL in connection.
    @param path API endpoint to call.
    @todo Allow custom SSL CA.
    @todo Write and point to a tutorial explaining how to set up and run a svfe-api-signer.
    """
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
        """!SVFEApiSigner implementation.

        @see `svdte.sign.Signer`
        """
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
