import logging
import argparse
import sys

from svdte.dte import DTEType
from svdte.schema import template_from

logging.basicConfig(level=logging.DEBUG)

argp = argparse.ArgumentParser()
argp.add_argument('--minimize', action='store_true', help='Omit optional properties')
argp.add_argument('--list', action='store_true', help='Omit optional properties')
argp.add_argument('DTE', nargs='*', type=str, help='Identifier of DTE asset to generate template for')
args = argp.parse_args()

if args.list:
    for k in DTEType:
        print("{}\t({})".format(k.name, k.value))
    sys.exit(0)

if __name__ == '__main__':
    k = args.DTE[0]
    v = getattr(DTEType, k.upper())
    print(template_from(v, minimize=bool(not args.minimize)))
