import argparse
import logging
import sys
import zlib
import json

from svdte.context import Context
from svdte.registry import DTEValue, DTECat
from svdte.ctrl import from_ctrl_str, ctrl_key_for, Ctrl
from svdte.store import StoreKey

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


argp = argparse.ArgumentParser()
argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
argp.add_argument('-v', action='count', default=0, help='Verbosity')
argp.add_argument('--test', action='store_true', help='Set control value')
argpsub = argp.add_subparsers(dest='sub')

argpa = argpsub.add_parser('ctrl')
argpa.add_argument('-t', '--doctype', dest='t',  type=str, default='FE', help='Set document for control value')
argpa.add_argument('current_index', type=int, help='Control value')

argpb = argpsub.add_parser('submit')
argpb.add_argument('submit_id', type=int, help='')

argpc = argpsub.add_parser('show')
argpc.add_argument('--format', type=str, choices=['hex', 'txt', 'int', 'json'], default='hex', help='Attempt format value for output')
argpc.add_argument('db_key', type=str, help='DB key to show')

argpd = argpsub.add_parser('delete')
argpd.add_argument('db_key', type=str, help='DB key to delete')

argpe = argpsub.add_parser('dump')
argpc.add_argument('db_prefix', type=str, help='Control value')

args = argp.parse_args()


if args.v == 1:
    logg.setLevel(logging.INFO)
elif args.v > 1:
    logg.setLevel(logging.DEBUG)

ctx = Context.from_config_path(args.c)
ctx.load_store()

env = DTEValue.ENV_PROD
if args.test:
    env = DTEValue.ENV_TEST


class Doer:

    def do_ctrl(self, ctx, args, env):
        store = ctx.get_store()
        emitter = ctx.emitter()
        doc = getattr(DTEValue, DTECat.DOC.name + '_' + args.t.upper())
        s = emitter.get_ctrl_str(doc, v=1, env=env)
        v = from_ctrl_str(s)
        k = ctrl_key_for(v[0], est=v[1], eno=v[2], pno=v[3], year=v[5], env=env)
        k = StoreKey.CTRL.value + k

        b = args.ctrl.to_bytes(4, byteorder='big')
        store.put(k, b, exist_ok=True)

        o = Ctrl(store)
        r = o.get_str(v[0], est=v[1], eno=v[2], pno=v[3], year=v[5], env=env)
        print(None, r,)


    def do_submit(self, ctx, args, env):
        store = ctx.get_store()
        emitter = ctx.emitter()
        k = int(env.value[1]).to_bytes(1)
        k += emitter.get_submit_domain()
        k = StoreKey.SUBMIT.value + k

        b = args.submit_id.to_bytes(4, byteorder='big')
        k = store.put(k, b, exist_ok=True)
        v = store.get(k)
        s = 'submit: {} {} {} ({})'.format(emitter, env, v, k.hex())
        return (None, s,)


    def do_delete(self, ctx, args, env):
        store = ctx.get_store()
        k = bytes.fromhex(args.db_key)
        err = None
        try:
            store.get(k)
        except FileNotFoundError:
            err = 'key not found: {}'.format(k.hex())
        if not err:
            s = input('deleting key {}, are you sure? (type: YESS)'.format(k.hex()))
            if s != 'YESS':
                logg.info('aborted')
            else:
                store.db.delete(k)
        return (err, k.hex(),)


    def do_show(self, ctx, args, env):
        store = ctx.get_store()
        k = bytes.fromhex(args.db_key)
        err = None
        try:
            v = store.get(k)
        except FileNotFoundError:
            err = 'Not found: ' + k.hex()

        r = None
        if args.format == 'hex':
            r = v.hex()
            #r = v.decode('utf-8')
        elif args.format == 'int':
            r = int.from_bytes(v, byteorder='big')
        else:
            r = zlib.decompress(v)
            if args.format == 'json':
                r = json.loads(r)
            else:
                r = r.decode('utf-8')
        return(err, r)


    def do_dump(self, ctx, args, env):
        store = ctx.get_store()
        for k in store.db:
            #logg.debug('k {}'.format(k))
            v = store.get(k)
            print('{}\n{}'.format(k, v.hex()))
        return(None, None)


o = Doer()
fc = getattr(o, 'do_' + args.sub)
err, r = fc(ctx, args, env)

if err:
    logg.error(err)
    sys.exit(1)

if r != None:
    print(r)
