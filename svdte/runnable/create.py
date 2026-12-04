import sys
import argparse
import logging

from svdte.context import Context
from svdte.entity import InformalEntity, TaxEntity
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValueReverse, DTECat, DTEValue
from svdte.act import ActivityType
from svdte.tax import Tax

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
    argp.add_argument('-r', type=str, help='Read recipient from directory')
    argp.add_argument('-u', action='store_true', help='Unregistered recipient')
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('-d', type=str, help='directory to write json result to')
    argp.add_argument('-x', action="append", type=str, default=[], help='add tax type')
    argp.add_argument('--ask-units', dest='ask_units', action='store_true', help='Enable unit count selection')
    argp.add_argument('--sec', '--secondary', dest='sec', action="store_true", help='Book as secondary activity')
    argp.add_argument('--ter', '--tertiary', dest='ter', action="store_true", help='Book as tertiary activity')
    argp.add_argument('-t', type=str, choices=['ccfe', 'fsee', 'fe'],  help='Type of invoice to generate')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    if args.sec and args.ter:
        logg.error('Cannot book for two activities (secondary and tertiary) simultaneously')

    ctx = Context.from_config_path(args.c)
    if args.sec:
        ctx.set_activity_type(ActivityType.SECONDARY)
    elif args.ter:
        ctx.set_activity_type(ActivityType.TERTIARY)
    logg.debug(ctx)

    typ = None
    if args.t == None:
        if args.u:
            typ = getattr(DTEValue, 'DOC_FE') 
        else:
            typ = getattr(DTEValue, 'DOC_CCFE') 
    else:
        #typ = getattr(DTEValue, typ_translate[])
        typ = getattr(DTEValue, 'DOC_FE')
    if args.u and typ in [DTEValue.DOC_CCFE]:
        raise ValueError('Unregistered entity with DTE saset only for registered.')
    doctyp = typ

    bob = None
    if args.r:
        if args.u:
            bob = InformalEntity.from_config_path(args.r)
        else:
            bob = TaxEntity.from_config_path(args.r)
    o = DTE(typ, ctx.emitter(), recipient=bob)

    taxes = []
    for k in args.x:
        typ = getattr(DTEValue, 'TAX_' + k.upper())
        taxes.append(Tax(typ))

    i = 0
    v = []
    z = 0.0
    while True:
        s = input('line {} amount: '.format(i))
        if len(s) == 0:
            break
        amount = float(s)
        logg.info('amount {}'.format(amount))
        description = input('line {} description: '.format(i))
        units = 1.0
        if args.ask_units:
            units = input('line {} units: '.format(i))
        ln = DTELine(amount, '0', description, service=True, typ=doctyp, quantity=units)
        for tax in taxes:
            ln.add_tax(tax)
        o.add_line(ln)
        i += 1

    # handle payments
    i = 0
    prompt = "payment type:\n\n"
    payment_types = [('cash', None,), ('bitcoin', None,), ('other crypto', 'shitcoin',), ('bank transfer', 'bank',), ('other', None,)]
    for v in payment_types:
        i += 1
        prompt += "{}) {}\n".format(i, v[0])

    s = ''
    while s == '':
        s = input(prompt)
        i = int(s)
        if i < 1 and i > 5:
            logg.error('invalid value ' + str(i))
            s = ''

    k = None
    v = payment_types[int(s)-1]
    if v[1] == None:
        k = v[0].upper()
    else:
        k = v[1].upper()

    k = "PAY_" + k
    payment_type = getattr(DTEValue, k)
    o.add_payment(payment_type, o.get_gross())

    # handle comment
    prompt = "Comment: "
    comment = input(prompt)
    if len(comment) > 0:
        o.set_comment(comment)

    # TODO: sane defaults, but needs to be set in config
    o.set(DTEValue.ENV_PROD)
    o.set(DTEValue.MODEL_PRIMARY)
    o.set(DTEValue.TRANSMIT_NORMAL)
    o.set(DTEValue.COND_SETTLED)

    r = None
    if args.d:
        r = o.export_dir(args.d)
    else:
        r = o.export()
    sys.stdout.write(r)


if __name__ == '__main__':
    main()
