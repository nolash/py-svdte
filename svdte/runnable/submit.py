import logging
import argparse
import sys
import os

from svdte.sign import SVFEApiSigner
from svdte.submit import Submitter
from svdte.dte import DTE
from svdte.registry import DTEValue
from svdte.context import Context

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


def main():
    argp = argparse.ArgumentParser('DTE signature and submission')
    argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
    argp.add_argument('-d', type=str, help='Directory to write signed or sealed JSON to')
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('--host', type=str, default='127.0.0.1', help='Signer host')
    argp.add_argument('--port', type=int, default=8080, help='Signer port')
    argp.add_argument('--ssl', action='store_true', help='Use SSL for signing')
    argp.add_argument('--submit', action='store_true', help='Submit signed JSON to official registration')
    argp.add_argument('--submit-id', dest='submit_id', type=int, default=0, help='Submission id')
    argp.add_argument('json_file', type=str, help='JSON file to submit')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    ctx = Context.from_config_path(args.c)

    dte = DTE.imprt_file(args.json_file)
    dte.set(DTEValue.ENV_PROD)
    dte.set(DTEValue.MODEL_PRIMARY)
    dte.set(DTEValue.TRANSMIT_NORMAL)
    dte.set(DTEValue.COND_SETTLED)

    o = SVFEApiSigner(ctx, args.host, args.port, ssl=args.ssl)
    pw_pk = ctx.get_cfg('SIGN_PASSPHRASE')
    if pw_pk == None:
        pw_pk = input('signature passphrase: ')
    pw = ctx.get_cfg('SUBMIT_PASSPHRASE')
    if pw == None:
        pw = input('submission passphrase: ')
    signature = o.sign(dte, pw_pk)

    if args.submit:
        o = Submitter(ctx, env=DTEValue.ENV_PROD)
        r = o.put_signed(dte, signature, pw_pk, pw_submit=pw, submit_id=args.submit_id)
    else:
        r = signature

    print (r)

if __name__ == '__main__':
    main()
