import logging
import argparse
import email.parser
import os
import uuid
import mimetypes
import json
import datetime
import sys
import csv

from svdte.dte import DTE, DTESeal, DTEValue
from svdte.entity import normalize_tax_number, normalize_registry_number
from svdte import ValidationType

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


class SVIVA:
    
    def __init__(self, matchall=False, period=None, w=sys.stdout):
        self.filter = {}
        self.filter['rcpt'] = {}
        self.filter['rcpt']['reg'] = []
        self.filter['rcpt']['tax'] = []
        self.matchall = matchall
        self.f = w
        self.w = csv.writer(self.f, delimiter=';')
        self.period_start = None
        self.period_end = None
        if period == None:
            period = datetime.datetime.now(datetime.UTC)
            period_year = period.year
            period_month = period.month
            if period_month == 1:
                period_month = 12
                period_year -= 1
            else:
                period_month -= 1
            self.period_start = datetime.datetime(year=period_year, month=period_month, day=1)
            if period_month == 12:
                period_month = 1
                period_year += 1
            else:
                period_month += 1
            self.period_end = datetime.datetime(year=period_year, month=period_month, day=1)
        logg.debug('iva period from {} to {}'.format(self.period_start, self.period_end))


    def __del__(self):
        self.f.close()


    def add_recipient(self, v, typ='reg'):
        self.filter['rcpt'][typ].append(v)


    #def check_schema(self, o, version=None):
    #    logg.warning('TODO: this is not a proper schema check')
    #    return o.get('receptor') != None


    def unwrap(self, o):
        if self.check_schema(o, version=None):
            return o
        v = o.get('dteJson')
        if v != None:
            return v
        raise ValueError('invalid data')


    def process(self, dte):
        match = False
        rcpt = dte.get_recipient()
        v = rcpt.get_registry_number()
        if v in self.filter['rcpt']['reg']:
            match = True
        v = rcpt.get_tax_number()
        if v in self.filter['rcpt']['tax']:
            match = True
            
        if not self.matchall and not match:
            logg.debug('skip unmatched recipient {}'.format(rcpt))
            return None
    
        tx_date = dte.get_datetime()
        if tx_date >= self.period_end or tx_date < self.period_start:
            logg.debug('skip entry outside period ({})'.format(tx_date))
            return
        
        tax = None
        try:
            tax = dte.get_tax_typ(DTEValue.TAX_VAT)
        except KeyError as e:
            logg.debug('no IVA found for {}: {}'.format(dte, e))
            return False

        tax = tax.get_total()
        tax = "{:.2f}".format(tax)
        net = dte.get_net()
        net = "{:.2f}".format(net)

        emit = dte.get_emitter()
        name = emit.get_name()
        reg = emit.get_registry_number()
        ref = dte.get_uu()

        logg.info('taxes {} net {}'.format(tax, net))
        self.w.writerow([tx_date.strftime("%d/%m/%Y"), "4", "03", ref, reg, name, "0.00", "0.00", "0.00", net, "0.00", "0.00", "0.00", tax, net, "", "1", "2", "4", "2", "3"])

    def process_old(self, o):
        match = False
        o = self.unwrap(o)
        oo = o['receptor']
        if oo['nrc']:
            v = oo['nrc'].replace('-', '')
            if v in self.filter['rcpt']['reg']:
                match = True
        elif oo['numDocumento']:
            v = oo['numDocumento'].replace('-', '')
            logg.debug('check tax {} vs {}'.format(v, self.filter['rcpt']['tax']))
            if v in self.filter['rcpt']['tax']:
                match = True
 
        if not self.matchall and not match:
            logg.debug('skip unmatched recipient {}'.format(oo))
            return None

        oo = o['identificacion']
        if oo['version'] > 3:
            #raise NotImplementedError('only support up to version 3, found version: ' + str(oo['version']))
            logg.warning('only support up to version 3, found version: ' + str(oo['version']))
        ds = oo['fecEmi']
        ts = oo['horEmi']
        tx_date = datetime.datetime.fromisoformat('{}T{}'.format(ds, ts))

        if tx_date >= self.period_end or tx_date < self.period_start:
            logg.debug('skip entry outside period ({})'.format(tx_date))
            return

        ref = oo['codigoGeneracion']

        oo = o['emisor']
        #seller = oo['nombreComercial']
        seller = oo['nombre']
        nrc = oo['nrc']

        oo = o['resumen']
        z_net = float(oo['totalGravada'])
        z_tax = 0
        tax = {}
        if oo['tributos']:
            for v in oo['tributos']:
                k = v['codigo']
                pct = self.tax.get(k)
                r = float(v['valor'])
                logg.debug('tax {}% -> {}'.format(pct / 10000, r))
                tax[k] = r
                z_tax += r

        ref_stripped = ref.replace('-', '')
        iva_amount = "{:.2f}".format(tax['20'])
        net_amount = "{:.2f}".format(z_net)

        self.w.writerow([tx_date.strftime("%d/%m/%Y"), "4", "03", ref_stripped, nrc, seller, "0.00", "0.00", "0.00", net_amount, "0.00", "0.00", "0.00", iva_amount, net_amount, "", "1", "2", "4", "2", "3"])


def process_json(s, adapter):
    o = DTE.imprt(s, validation_type=ValidationType.PASS)
    r = None
    try:
        r = adapter.process(o)
    except KeyError as e:
        logg.error('process error {}'.format(e))
    return r


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('-f', type=str, help='Output dir')
    argp.add_argument('--rcpt-reg', dest='rcpt_reg', type=str, action='append', default=[], help='add recipient match on registry id')
    argp.add_argument('--rcpt-tax', dest='rcpt_tax', type=str, action='append', default=[], help='add recipient match on tax id')
    argp.add_argument('jsondir', type=str, help='maildir to process')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    adapter = SVIVA()
    for v in args.rcpt_reg:
        v = normalize_registry_number(v)
        adapter.add_recipient(v)
    for v in args.rcpt_tax:
        v = normalize_tax_number(v)
        adapter.add_recipient(v, typ='tax')

    dp = args.jsondir
    for fn in os.listdir(dp):
        if fn[-5:] != '.json':
            continue
        fp = os.path.join(dp, fn)
        if os.path.isdir(fp):
            logg.debug('skip dir {}'.format(fp))
            continue
        logg.info('checking file {}'.format(fp))
        f = open(fp, 'rb')
        b = f.read()
        f.close()
        s = None
        try:
            s = b.decode('utf-8-sig')
            logg.debug('utf-8 sig decode ok')
        except UnicodeError:
            s = b.decode('latin1')
            logg.debug('latin1 decode ok')
        try:
            r = process_json(s, adapter)
        except Exception as e:
            logg.error('gave up processing {}: {}'.format(fp, e)) 
        

if __name__ == '__main__':
    main()
