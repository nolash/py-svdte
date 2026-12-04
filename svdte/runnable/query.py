import logging
import argparse
import sys
import os

from svdte.submit import Submitter
from svdte.dte import DTE
from svdte.registry import DTEValue, DTECat
from svdte.context import Context


logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


def main():
    k = DTECat.DOC.name + '_'
    l = len(k)
    typs = []
    for v in dir(DTEValue):
        if v[:l] == k:
            r = v.split('_', maxsplit=1)
            typs.append(r[1])
    argp = argparse.ArgumentParser('DTE signature and submission')
    argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
    argp.add_argument('--nit', type=str, help='Override tax number in configuration')
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('-f', type=str, help='Load data to check from DTE json (takes precedence over -u and -t')
    argp.add_argument('-u', type=str, help='UUID eneration code to check')
    argp.add_argument('-t', type=str.upper, choices=typs, help='DTE type to check')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    ctx = Context.from_config_path(args.c)

    uu = None
    typno = None
    nit = None
    if args.f:
        o = DTE.imprt_file(args.f)
        typ = o.typ
        uu = o.get_uu()
        rcpt = o.get_emitter()
        nit = rcpt.get_nit()
    else:
        uu = args.u
        typ = getattr(DTEValue, DTECat.DOC.name + '_' + args.t)
        nit = args.nit
        if nit == None:
            nit = ctx.nit()

    o = Submitter(ctx)

    pw = ctx.get_cfg('SUBMIT_PASSPHRASE')
    if pw == None:
        pw = input('passphrase: ')

    r = o.get(uu, typ, nit, pw=pw)
    print(r)


if __name__ == '__main__':
    main()
