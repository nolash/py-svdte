import sys
import argparse
import logging

from svdte.context import Context

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()

argp = argparse.ArgumentParser()
argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
argp.add_argument('-v', action='count', default=0, help='Verbosity')
args = argp.parse_args()

if args.v == 1:
    logg.setLevel(logging.INFO)
elif args.v > 1:
    logg.setLevel(logging.DEBUG)

ctx = Context.from_config_path(args.c)
logg.debug(ctx)
