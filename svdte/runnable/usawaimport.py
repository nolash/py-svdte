import logging
import argparse
import os

from usawa.config import load_config as load_config_usawa
from usawa.context import UsawaContext

from svdte.dte import DTE
from svdte.entity import SelfEntity
from svdte.context import Context
from svdte.config import load_config
from svdte.adapter.usawa import UsawaAdapter
from svdte.schema import ValidationType
from svdte.error import IrrelevantEntityError

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('-i', type=str, help='Ledger input path')
    argp.add_argument('-c', type=str, help='Configuration directory')
    argp.add_argument('data_dir', type=str, help='json file to import')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    emitter = SelfEntity.from_config_path(args.c)
    cfgl = load_config(args.c)
    usawa_config_dir = os.path.join(args.c, 'usawa')
    ctxl = Context(emitter, cfg=cfgl)
    cfgr = load_config_usawa(usawa_config_dir)
    ctxr = UsawaContext(cfgr)
    ctxr.init(args=args)
    adapter = UsawaAdapter(ctxl, ctxr)
    for v in os.listdir(args.data_dir):
        fp = os.path.join(args.data_dir, v)
        try:
            o = DTE.imprt_file(fp, validation_type=ValidationType.PASS)
        except Exception as e:
            logg.error('unreadable file {}: {}'.format(fp, e))
            continue
        r = None
        try:
            r = adapter.parse(o)
        except IrrelevantEntityError:
            logg.debug('neither side matches entity for file {} dte {}'.format(fp, o))
            continue
        print("file: " + fp)
        print(r)
        r.start()


if __name__ == '__main__':
    main()
