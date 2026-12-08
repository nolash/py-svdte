import logging
import argparse

from svdte.dte import DTE, DTESeal, DTEValue

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('-s', '--seal', dest='s', type=str, help='Load seal from import file')
    argp.add_argument('-o', action='store_true', help='Output json')
    argp.add_argument('json_file', type=str, help='json file to import')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    o = DTE.imprt_file(args.json_file)
    
    if args.s:
        v = DTESeal.imprt(args.s)
        v.apply(o)

    r = o.export_finalized()
    if args.o:
        print(r)


if __name__ == '__main__':
    main()
