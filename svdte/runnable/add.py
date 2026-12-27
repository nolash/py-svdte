import sys
import argparse
import logging

from svdte.context import Context
from svdte.entity import InformalEntity, TaxEntity
from svdte.dte import DTE, DTELine
from svdte.registry import DTEValueReverse, DTECat, DTEValue
from svdte.act import ActivityType
from svdte.tax import Tax
from svdte.receipt.email import ReceiptEmail
from svdte.sign import SVFEApiSigner
from svdte.submit import Submitter

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


class SubmissionReceiptSender(ReceiptEmail):

    def callback(self, item, dte, s, extra=None):
        if s == 'SUBMIT':
            return self.send(dte, extra['recipients'], extra=extra)


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-c', type=str, default='.config', help='Configuation directory')
    argp.add_argument('--rcpt-config', dest='rcpt_config', type=str, help='Read recipient from directory')
    argp.add_argument('-u', action='store_true', help='Unregistered recipient')
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('--host', type=str, default='127.0.0.1', help='Signer host')
    argp.add_argument('--port', type=int, default=8080, help='Signer port')
    argp.add_argument('--ssl', action='store_true', help='Use SSL for signing')
    #argp.add_argument('-d', type=str, help='directory to write json result to')
    argp.add_argument('--dry', action='store_true', default=False, help='dry run, do not commit changes to store')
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
    signer = SVFEApiSigner(ctx, args.host, args.port, ssl=args.ssl)
    pw = ctx.get_cfg('SIGN_PASSPHRASE')
    if pw == None:
        pw = input('signature passphrase: ')
        ctx.override_cfg('SIGN_PASSPHRASE', pw)
    ctx.set_signer(signer)

    env = None
    if ctx.get_cfg('SUBMIT_PROD'):
        env = DTEValue.ENV_PROD
    else:
        env = DTEValue.ENV_TEST
    submitter = Submitter(ctx, env=env)
    pw = ctx.get_cfg('SUBMIT_PASSPHRASE')
    if pw == None:
        pw = input('submission passphrase: ')
        ctx.override_cfg('SUBMIT_PASSPHRASE', pw)
    ctx.set_submitter(submitter)
    ctx.load_queue()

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
    if args.rcpt_config:
        if args.u:
            bob = InformalEntity.from_config_path(args.r)
        else:
            bob = TaxEntity.from_config_path(args.r)

    if bob == None:
        logg.error('recipient missing')
        sys.exit(1)

    o = DTE(typ, ctx.emitter(), recipient=bob)
    o.set(env, replace=True)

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

    if args.dry:
        return

    o.commit()
    ctx.store.put_dte(o)
    ctx.queue.add_dte(o)
    ctx.queue.start(o.get_uu(), o.get_ctrl())

    r = o.export()
    sys.stdout.write(r)


if __name__ == '__main__':
    main()
