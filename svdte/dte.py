import json
import os
import csv
import enum
import logging

logg = logging.getLogger('dte')

script_path = os.path.realpath(os.path.dirname(__file__))
data_path = os.path.join(script_path, 'data')
item_path = os.path.join(data_path, 'fields.csv')

i = 0
fields = {}
f = open(item_path, 'r')
while True:
    i += 1
    v = f.readline()
    if len(v) == 0:
        break
    o = v.split(b'\x09'.decode('ascii'))
    r = None
    try:
        r = o[2].upper()
    except IndexError:
        continue
    for k in r.split(','):
        if fields.get(k) == None:
            fields[k] = []
        fields[k].append(i)
f.close()
fieldcount = i


i = 0
vals = {}
item_path = os.path.join(data_path, 'values.csv')
f = open(item_path, 'r')
while True:
    i += 1
    v = f.readline()
    if len(v) == 0:
        break
    v = v.split("\t")
    vals[v[2]] = (v[0], v[1], v[3],)
f.close()
DTEValue = enum.Enum('DTEValue', vals)


class DTEType(enum.Enum):
    CCFE = 'Fiscal invoice with VAT'
    FSEE = 'Fiscal invoice without VAT'
    CDE = 'Donation'
    CDR = 'Withholding'
vals = None




class DTE:
    
    def __init__(self, typ):
        k = typ.value
        logg.debug('New document ' + k)
        self.typ = typ
        self.v = []
        for i in range(fieldcount):
            self.v.append(None)
        self.k = fields[typ.name]


    def validate(self, v):
        k = int(v.value[0])
        if k not in self.k:
            raise ValueError('invalid field {} for document type, have {}'.format(k, self.k))
        return v


    def set(self, v):
        v = self.validate(v) 
