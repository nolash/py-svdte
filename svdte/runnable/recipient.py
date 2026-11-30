import argparse
import logging
import gettext
import os

from svdte.locale import tr as _
from svdte.search import Search
from svdte.dte import DTECat, DTEValue
from svdte.ident import Ident, IdentType
from svdte.entity import TaxEntity, InformalEntity
from svdte.entity import to_config as entity_to_config
from svdte.loc import DomesticLocation
from svdte.act import Activity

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
    argp.add_argument('--store', action='store_true', help=_('If set, stores recipient to the configuration subdirectory, under the label name'))
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)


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
        s = input(ps('District'))
        v = srch.get_name(s, DTECat.DISTRICT)
        r = None
        if len(v) > 1:
            search_select(v)
            s = input(ps('Select'))
            r = v[int(s)]
        elif len(v) == 1:
            r = v[0]
        if r == None:
            logg.debug('no district match for {}'.format(s))
        o['loc'] = DomesticLocation(getattr(DTEValue, r))
        logg.info('location {}'.format(o['loc']))


    def input_contactable(o):
        o['email'] = input(ps('Email'))
        o['phone'] = input(ps('Phone'))
        o['address'] = input(ps('Address'))


    def input_identifiable(o):
        o['email'] = input(ps('Email'))
        o['phone'] = input(ps('Phone'))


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
                #k = getattr(DTEValue, v[int(s)])
                r.append(Activity(v[int(s)]))
            elif len(v) == 1:
                #k = getattr(DTEValue, v[0])
                r.append(Activity(v[0]))
            else:
                logg.warning('no match for {}'.format(s))
                continue
            if i == 2:
                break
            i += 1
        o['act'] = r


    def input_reg(o):
        s = input(ps('NIT'))
        o['nit'] = s
        s = input(ps('NRC'))
        o['nrc'] = s

       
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
        input_identifiable(o)
    else:
        o['ident'] = Ident(IdentType.OTHER, _('unknown'))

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

    if args.store:
        fp = os.path.join(args.c, r.label)
        os.makedirs(fp)
        fp = os.path.join(fp, r.label + '.ini')
        f = open(fp, 'w')
        entity_to_config(r, w=f)
        print(fp)
        f.close()
    else:
        entity_to_config(r)


if __name__ == '__main__':
    main()
