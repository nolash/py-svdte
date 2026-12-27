import logging
import argparse

from svdte.dte import DTE, DTESig, DTESeal, DTEValue
from svdte.context import Context

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('-y', '--sig', dest='y', type=str, help='Load signature from import file')
    argp.add_argument('-x', '--seal', dest='x', type=str, help='Load seal from import file')
    argp.add_argument('-o', action='store_true', help='Output json')
    argp.add_argument('-s', '--store', dest='store', action='store_true', help='Store DTE in store.')
    argp.add_argument('input_file', type=str, help='JSON or signature blob file to import DTE asset from')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    have_sig = False
    o = None
    try:
        o = DTE.from_signature_file(args.input_file)
        have_sig = True
        logg.info('found DTE from signature file')
    except Exception as e:
        o = DTE.imprt_file(args.input_file)
        logg.info('found DTE from JSON file')

    if args.y:
        if have_sig:
            raise ValueError('input file is signature file, and signature override selected')
        v = DTESig.imprt(args.y)
        v.apply(o)   

    if args.x:
        v = DTESeal.imprt(args.x)
        v.apply(o)

    if args.store:
        ctx = Context.from_config_path(args.c)
        ctx.load_store()
        store = ctx.get_store()
        store.put_dte(o)

        rcpt = o.get_recipient()
        try:
            store.put_entity(rcpt)
        except NotImplementedError:
            pass

    r = o.export_finalized()
    if args.o:
        print(r)


if __name__ == '__main__':
    main()
