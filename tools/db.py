import argparse
import logging
import sys

from svdte.context import Context
from svdte.registry import DTEValue, DTECat
from svdte.ctrl import from_ctrl_str, ctrl_key_for, Ctrl
from svdte.store import StoreKey

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()

argp = argparse.ArgumentParser()
argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
argp.add_argument('-v', action='count', default=0, help='Verbosity')
argp.add_argument('--ctrl', type=int, help='Set control value')
argp.add_argument('--test', action='store_true', help='Set control value')
argp.add_argument('--doc', type=str, default='FE', help='Set document for control value')
argp.add_argument('--submit', type=int, help='Set submission id value')
argp.add_argument('--delete', type=str, help='Hex key to delete')
argp.add_argument('--show', type=str, help='Hex key to show value for')
args = argp.parse_args()

if args.v == 1:
    logg.setLevel(logging.INFO)
elif args.v > 1:
    logg.setLevel(logging.DEBUG)


ctx = Context.from_config_path(args.c)
ctx.load_store()
store = ctx.get_store()
emitter = ctx.emitter()

env = DTEValue.ENV_PROD
if args.test:
    env = DTEValue.ENV_TEST

if args.ctrl:
    doc = getattr(DTEValue, DTECat.DOC.name + '_' + args.doc.upper())
    s = emitter.get_ctrl_str(doc, v=1, env=env)
    v = from_ctrl_str(s)
    k = ctrl_key_for(v[0], est=v[1], eno=v[2], pno=v[3], year=v[5], env=env)
    k = StoreKey.CTRL.value + k

    b = args.ctrl.to_bytes(4, byteorder='big')
    store.put(k, b, exist_ok=True)

    o = Ctrl(store)
    r = o.get_str(v[0], est=v[1], eno=v[2], pno=v[3], year=v[5], env=env)
    print('ctrl: ' + r)


if args.submit:
    k = int(env.value[1]).to_bytes(1)
    k += emitter.get_submit_domain()
    k = StoreKey.SUBMIT.value + k

    b = args.submit.to_bytes(4, byteorder='big')
    k = store.put(k, b, exist_ok=True)
    v = store.get(k)
    print('submit: {} {} {} ({})'.format(emitter, env, v, k.hex()))


err = None
if args.delete:
    k = bytes.fromhex(args.delete)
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

if err:
    logg.error(err)
    sys.exit(1)


err = None
if args.show:
    k = bytes.fromhex(args.show)
    v = store.get(k)
    print('{}: {}'.format(k.hex(), v.hex()))
