import sys
import argparse
import logging

from svdte.context import Context
from svdte.entity import Entity, TaxEntity

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()

argp = argparse.ArgumentParser()
argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
argp.add_argument('-r', type=str, help='Read recipient from directory')
argp.add_argument('-u', action='store_true', help='Unregistered recipient')
argp.add_argument('-v', action='count', default=0, help='Verbosity')
argp.add_argument('-t', type=str, default='ccfe', choices=['ccfe', 'fsee', 'fe'],  help='Type of invoice to generate')
args = argp.parse_args()

if args.v == 1:
    logg.setLevel(logging.INFO)
elif args.v > 1:
    logg.setLevel(logging.DEBUG)

ctx = Context.from_config_path(args.c)
logg.debug(ctx)

bob = None
if args.r:
    if args.u:
        bob = Entity.from_config_path(args.r)
    else:
        bob = TaxEntity.from_config_path(args.r)
