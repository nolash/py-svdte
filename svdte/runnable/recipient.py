import argparse
import logging
import gettext
import os

from svdte.locale import tr as _
from svdte.search import Search
from svdte.dte import DTECat, DTEValue
from svdte.ident import Ident
from svdte.entity import TaxEntity, InformalEntity
from svdte.entity import entity_to_config, normalize_email, normalize_phone_number, normalize_tax_number, normalize_registry_number
from svdte.loc import DomesticLocation
from svdte.act import Activity
from svdte.context import Context

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-c', type=str, default='.config', help=_('Configuation directory'))
    argp.add_argument('-s', type=str, help=_('Store locator'))
    argp.add_argument('-u', action='store_true', help=_('Unregistered recipient'))
    argp.add_argument('-i', '--identify', dest='i', action='store_true', help=_('Register identifiable information'))
    argp.add_argument('-v', action='count', default=0, help=_('Verbosity'))
    argp.add_argument('--label', type=str, help=_('Set label for the recipient.'))
    argp.add_argument('--ini', action='store_true', help=_('If set, stores recipient to the configuration subdirectory, under the label name'))
    argp.add_argument('--store', action='store_true', help=_('If set, stores recipient to the store'))
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    ctx = Context.from_config_path(args.c)

    def promptstring(v):
        return _(v) + ': '
    ps = promptstring


    srch = Search()
    def input_common(o):
        o['name'] = input(ps('Name'))
        o['country'] = 'SV'
        if args.u:
            o['country'] = input(ps('Country'))


    def search_select(a, clas=DomesticLocation):
        r = []
        for i, v in enumerate(a):
            o = clas(getattr(DTEValue, v))
            print('{}: {}'.format(i, str(o)))
            r.append(v)
        return r


    def input_domestic(o):
        r = None
        while True:
            s = input(ps('District'))
            v = srch.get_name(s, DTECat.DISTRICT)
            if len(v) > 1:
                search_select(v)
                s = input(ps('Select'))
                try:
                    r = v[int(s)]
                    break
                except ValueError:
                    logg.debug('invalid input {}'.format(s))
                    continue
                except IndexError:
                    logg.debug('out of range')
                    continue
            elif len(v) == 1:
                r = v[0]
                break
            if r == None:
                logg.debug('no district match for {}'.format(s))
                continue
        o['loc'] = DomesticLocation(getattr(DTEValue, r))
        logg.info('location {}'.format(o['loc']))


    def input_contactable(o):
        v = None
        while True:
            v = input(ps('Email'))
            try:
                v = normalize_email(v)
                break
            except Exception as e:
                logg.error('invalid email: {}'.format(e))
                continue
        o['email'] = v

        v = None
        while True:
            v = input(ps('Phone'))
            try:
                v = normalize_phone_number(v)
                break
            except Exception as e:
                logg.error('invalid phone: {}'.format(e))
                continue
        o['phone'] = v

        o['address'] = input(ps('Address'))


    def input_activity(o):
        i = 0
        k = [_('Primary activity'), _('Secondary activity'), _('Tertiary activity')]
        r = []
        while True:
            s = input(ps(k[i]))
            if len(s) == 0:
                if i > 0:
                    break
                logg.error('need at least one activity')
                continue
            v = srch.get(s, DTECat.ACT)
            if len(v) > 1:
                search_select(v, clas=Activity)
                s = input(ps('Select'))
                typ = v[int(s)]  
                r.append(Activity(typ))
            elif len(v) == 1:
                typ = v[0]
                r.append(Activity(typ))
            else:
                logg.warning('no match for {}'.format(s))
                continue
            if i == 2:
                break
            i += 1
        o['act'] = r


    def input_reg(o):
        v = None
        while True:
            v = input(ps('NIT'))
            try:
                v = normalize_tax_number(v)
                break
            except Exception as e:
                logg.error('invalid nit: {}'.format(e))
                continue
        o['nit'] = v
        while True:
            v = input(ps('NRC'))
            try:
                v = normalize_registry_number(v)
                break
            except Exception as e:
                logg.error('invalid nrc: {}'.format(e))
                continue
        o['nrc'] = v

    o = {}
    input_common(o)

    if o['country'] == 'SV':
        while o.get('loc') == None:
            input_domestic(o)

    if not args.u:
        input_reg(o)
        while o.get('act') == None:
            input_activity(o)

    if args.i:
        input_contactable(o)
        #input_identifiable(o)
    else:
        o['ident'] = Ident(DTEValue.IDENT_OTHER, _('unknown'))

    r = None
    if o.get('act'):
        r = TaxEntity(
                name=o.get('name'),
                email=o.get('email'),
                phone=o.get('phone'),
                location=o.get('loc'),
                ident=o.get('ident'),
                registry_number=o.get('nrc'),
                tax_number=o.get('nit'),
                activity=o.get('act')[0],
                label=args.label,
                )
        for i, v in enumerate(o.get('act')):
            if i == 0:
                continue
            r.add_act(v)
    else:
        r = InformalEntity(
                name=o.get('name'),
                email=o.get('email'),
                phone=o.get('phone'),
                location=o.get('loc'),
                ident=o.get('ident'),
                label=args.label,
                )

    if args.ini:
        fp = os.path.join(args.c, r.label)
        os.makedirs(fp)
        fp = os.path.join(fp, r.label + '.ini')
        f = open(fp, 'w')
        entity_to_config(r, w=f)
        print(fp)
        f.close()


    if args.store:
        ctx.load_store()
        store = ctx.get_store()
        try:
            store.put_entity(r)
        except FileExistsError:
            logg.error('entity already exists in store')

    print(entity_to_config(r))


if __name__ == '__main__':
    main()
