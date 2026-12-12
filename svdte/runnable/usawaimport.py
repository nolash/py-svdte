import logging
import argparse
import os
import io
import mimetypes

from usawa.config import load_config as load_config_usawa
from usawa.context import UsawaContext
from usawa.asset import Asset

from svdte.dte import DTE
from svdte.entity import SelfEntity
from svdte.context import Context
from svdte.config import load_config
from svdte.adapter.usawa import UsawaAdapter
from svdte.schema import ValidationType
from svdte.error import IrrelevantEntityError
from svdte.util import from_imprtname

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
    assets = {}
    for v in os.listdir(args.data_dir):
        r = from_imprtname(v)
        if r == None:
            continue
        ref = r[0]
        tax = r[1]
        ctrl = r[2]
        v = os.path.realpath(os.path.join(args.data_dir, v))
        mime = mimetypes.guess_type(v)[0]
        (slug, ext) = os.path.splitext(v)
        f = open(v, 'rb')
        asset = Asset.from_io(f, v, mimetype=mime, ref=ref, slug=slug)
        k = asset.get_digest()
        f.seek(0)
        v = f.read()
        f.close()
        ctxr.resolver.put(k, v)
        try:
            ctxr.store.add_asset(asset)
            logg.info('add pdf asset {} for ref {}'.format(asset, ref))
        except FileExistsError:
            logg.debug('skip storing existing asset {}'.format(asset))
        if assets.get(ref) == None:
            assets[ref] = []
        assets[ref].append(asset)

    for v in os.listdir(args.data_dir):
        fp = os.path.join(args.data_dir, v)
        asset_fp = os.path.basename(v)
        asset_fp = os.path.join(args.data_dir, asset_fp + '.pdf')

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
        except FileExistsError:
            logg.debug('already committed {} dte {}'.format(fp, o))
            continue
        for asset in assets[o.get_uu()]:
            r.entry.attach(asset)
        print("file: " + fp)
        print(r)
        r.start()


if __name__ == '__main__':
    main()
