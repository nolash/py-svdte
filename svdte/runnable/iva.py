import logging
import argparse
import email.parser
import os
import uuid
import mimetypes
import json
import datetime

from svdte.dte import DTE, DTESeal, DTEValue
from svdte import ValidationType

logging.basicConfig(level=logging.WARNING)
logg = logging.getLogger()


def process_json(s, period_start, period_end):
    logg.debug('{} {} {}'.format(period_start, period_end, s))
    r = DTE.imprt(s, validation_type=ValidationType.PASS)


def main():
    argp = argparse.ArgumentParser()
    argp.add_argument('-v', action='count', default=0, help='Verbosity')
    argp.add_argument('-f', type=str, help='Output dir')
    argp.add_argument('--rcpt-reg', dest='rcpt_reg', type=str, action='append', default=[], help='add recipient match on registry id')
    argp.add_argument('--rcpt-nit', dest='rcpt_nit', type=str, action='append', default=[], help='add recipient match on tax id')
    argp.add_argument('jsondir', type=str, help='maildir to process')
    args = argp.parse_args()

    if args.v == 1:
        logg.setLevel(logging.INFO)
    elif args.v > 1:
        logg.setLevel(logging.DEBUG)

    period = None
    period_start = None
    period_end = None
    if period == None:
        period = datetime.datetime.now(datetime.UTC)
        period_year = period.year
        period_month = period.month
        if period_month == 1:
            period_month = 12
            period_year -= 1
        else:
            period_month -= 1
        period_start = datetime.datetime(year=period_year, month=period_month, day=1)
        if period_month == 12:
            period_month = 1
            period_year += 1
        else:
            period_month += 1
        period_end = datetime.datetime(year=period_year, month=period_month, day=1)
    logg.debug('iva period from {} to {}'.format(period_start, period_end))

    dp = args.jsondir
    for fn in os.listdir(dp):
        fp = os.path.join(dp, fn)
        f = open(fp, 'r')
        s = f.read()
        f.close()
        process_json(s, period_start, period_end)


if __name__ == '__main__':
    main()
