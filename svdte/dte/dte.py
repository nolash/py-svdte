import json
import os
import enum
import datetime

from svdte.base import Exportable
from .registry import logg, fieldcount, fields, fieldinfo, DTEType, DTECat, DTEValue


class DTELine:

    def __init__(self, num, unitprice, desc, quantity=1, unit=DTEValue.UNIT_DEFAULT, goods=False, service=False, tax=None):
        self.num = int(num)
        self.desc = desc
        self.unit = unit
        self.qty = float(quantity)
        self.cost = float(unitprice)
        self.typ = []
        if tax == None:
            tax = default_tax
        self.tax = tax
        if goods:
            self.typ = DTEValue.PROD_GOODS
        if service:
            if goods:
                self.typ = DTEValue.PROD_BOTH
            else:
                self.typ = DTEValue.PROD_SERVICE
        if len(self.typ) == 0:
            self.typ = DTEValue.PROD_OTHER


    def serialize(self):
        unitprice = round(self.cost, 2)
        o = {
            'numItem': self.num,
            'tipoItem': self.typ.value[1],
            'descripcion': self.desc,
            'cantidad': self.qty,
            'uniMedida': self.unit.value[1],
            'precioUni': unitprice,
            'ventaGravada': round(unitprice * self.qty, 2),
            'ventaExenta': 0,
            'montoDescu': 0,
            'ventaNoSuj': 0,
            "tributos": [self.tax.typ.value[1]],
            }
        return o


class DTE(Exportable):
    
    def __init__(self, typ, emitter, recipient=None):
        k = typ.value
        logg.debug('New document ' + k)
        self.typ = typ
        self.v = []
        for i in range(fieldcount):
            self.v.append(None)
        self.k = fields[typ.name]
        self.dt = None
        self.accountunit = "USD"
        self.emit = emitter
        self.rcpt = recipient
        self.lines = []


    def validate(self, v, replace=False):
        k = int(v.value[0])
        if k not in self.k:
            raise ValueError('invalid field {} for document type, have {}'.format(k, self.k))
        if not replace:
            if self.v[k] != None:
                raise PermissionError('value exists')
        return v


    def set(self, o, replace=False):
        o = self.validate(o, replace=replace)
        k = o.value[0]
        v = o.value[1]
        self.v[k] = v


    def serialize(self):
        self.dt = datetime.datetime.now(datetime.timezone.utc)
        version = 4
        env = int(DTECat.ENV.value)
        doc = int(DTECat.DOC.value)
        mod = int(DTECat.MODEL.value)
        trans = int(DTECat.TRANSMIT.value)
        o = {
                'version': version,
                'ambiente': self.v[env],
                'numeroControl': None,
                'codigoGeneracion': None,
                'tipoDte': self.v[doc],
                'tipoModelo': self.v[mod],
                'tipoOperaction': None,
                'tipoContingencia': None,
                }
        o = {
                'identification': o,
                'documentoRelacionado': None,
                }
        emitter = self.emit.serialize()
        o['emisor'] = emitter
        if self.typ in [DTEType.CCFE, DTEType.FSEE]:
            rcpt = self.rcpt.serialize()
            o['receptor'] = rcpt

        lines = []
        for v in self.lines:
            lines.append(v.serialize())
        o['cuerpoDocumento'] = lines
        return o


    def add_line(self, value, desc, quantity=1, unit=DTEValue.UNIT_DEFAULT, goods=False, service=False, tax=None):
        i = len(self.lines) + 1
        o = DTELine(i, value, desc, quantity=quantity, unit=unit, goods=goods, service=service, tax=tax)
        self.lines.append(o)


    def __str__(self):
        s = ''
        for k in self.k:
            s += "CAT-{:03d} {}: {}\n".format(k, fieldinfo[k], self.v[k])
        return s
