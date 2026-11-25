import json
import os
import enum
import datetime
import uuid

from svdte.base import Exportable
from svdte.tax import Tax 
from .registry import logg, fieldcount, fields, fieldinfo, DTEType, DTECat, DTEValue

zero_uuid = '00000000-0000-0000-0000-000000000000'

default_tax = DTEValue.TAX_VAT

# TODO: This should be solved through reverse lookup from code to key
class DTECtrl(enum.Enum):
    EST01 = 'S'
    EST02 = 'M'
    EST04 = 'B'
    EST07 = 'P'
   

class DTEPayment:

    def __init__(self, typ, val):
        self.typ = typ
        self.val = float(val)


    def serialize(self):
        o = {
                "codigo": self.typ.value[1],
                "montoPago": round(self.val, 2),
                "plazo": None,
                "referencia": "",
                "periodo": None,
                }
        return o


class DTELine:

    def __init__(self, num, unitprice, localcode, desc, quantity=1, unit=DTEValue.UNIT_DEFAULT, goods=False, service=False, tax=None):
        self.code = localcode
        self.uu = uuid.uuid4()
        self.num = int(num)
        self.desc = desc
        self.unit = unit
        self.qty = float(quantity)
        self.cost = float(unitprice)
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
        if self.typ == None:
            self.typ = DTEValue.PROD_OTHER
        unitprice = round(self.cost, 2)
        self.total = round(unitprice * self.qty, 2)


    def serialize(self):
        unitprice = round(self.cost, 2)
        o = {
            'numItem': self.num,
            'tipoItem': int(self.typ.value[1]),
            'descripcion': self.desc,
            'numeroDocumento': str(self.uu),
            'codigo': self.code,
            'cantidad': self.qty,
            'uniMedida': int(self.unit.value[1]),
            'precioUni': unitprice,
            'ventaGravada': self.total,
            'ventaExenta': 0,
            'montoDescu': 0,
            'ventaNoSuj': 0,
            'codTributo': None,
            'tributos': [self.tax.typ.value[1]],
            'psv': 0,
            'noGravado': 0,

            }
        return o


class DTE(Exportable):

    account_unit = 'USD'
    
    def __init__(self, typ, emitter, recipient=None):
        k = typ.value
        logg.debug('New document ' + k)
        self.uu = uuid.uuid4()
        self.typ = typ
        self.v = []
        for i in range(fieldcount):
            self.v.append(None)
        doc = None
        if typ == DTEType.CCFE:
            doc = DTEValue.DOC_FISCAL
        if typ == DTEType.FE:
            doc = DTEValue.DOC_INVOICE
        self.v[int(DTECat.DOC.value)] = doc.value[1]
        self.v[int(DTECat.GEN.value)] = DTEValue.GEN_ELECTRONIC.value[1]
        self.v[int(DTECat.EST.value)] = DTEValue.EST_HEAD.value[1]
        self.k = fields[typ.name]
        self.dt = None
        self.accountunit = "USD"
        self.emit = emitter
        self.rcpt = recipient
        self.lines = []
        self.pay = []


    def get_ctrl(self):
        doc = int(self.v[int(DTECat.DOC.value)])
        v = self.v[int(DTECat.EST.value)]
        est = getattr(DTECtrl, 'EST' + v).value
        return 'DTE-03-{}000P001-000000000000001'.format(est, doc, est)


    def get_uu(self):
        s = str(self.uu)
        return s.upper()


    def get_type(self):
        return self.typ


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
                'numeroControl': self.get_ctrl(),
                'codigoGeneracion': self.get_uu(),
                'tipoDte': self.v[doc],
                'tipoModelo': int(self.v[mod]),
                'tipoOperacion': int(self.v[trans]),
                'tipoContingencia': None,
                'motivoContin': None,
                'fecEmi': self.dt.strftime('%Y-%m-%d'),
                'horEmi': self.dt.strftime('%H:%M:%S'),
                'tipoMoneda': self.account_unit,
                }
        o = {
                'identificacion': o,
                'documentoRelacionado': None,
                'otrosDocumentos': None,
                'apendice': None,
                'ventaTercero': None,
                }
        emitter = self.emit.serialize()
        o['emisor'] = emitter
        if self.typ in [DTEType.CCFE, DTEType.FSEE]:
            rcpt = self.rcpt.serialize()
            o['receptor'] = rcpt

        # process all invoice line items
        lines = []
        z_tax = {}
        for v in self.lines:
            (net, tax) = v.tax.apply(v.total)
            k = v.tax.typ.value[1]
            if z_tax.get(k) == None:
                z_tax[k] = v.tax
            lines.append(v.serialize())
        o['cuerpoDocumento'] = lines

        payments = []
        for v in self.pay:
            payments.append(v.serialize())

        tributos = []
        z_net = 0.0
        z_gross = 0.0
        for k in z_tax.keys():
            tributos.append(z_tax[k].serialize())
            z_net += z_tax[k].net
            z_gross += z_tax[k].gross


        o['resumen'] = {
                'totalGravada': z_net,
                'totalExenta': 0,
                'totalNoSuj': 0,
                'descuGravada': 0,
                'descuExenta': 0,
                'descuNoSuj': 0,
                'porcentajeDescuento': 0,
                'totalDescu': 0,
                'subTotal': z_net,
                'subTotalVentas': z_net,
                'ivaPerci': 0,
                'ivaRete': 0,
                'observaciones': None,
                'montoTotalOperacion': z_gross,
                'totalNoGravado': 0,
                'totalPagar': z_gross,
                'totalLetras': None,
                'saldoFavor': 0,
                'condicionOperacion': int(self.v[int(DTECat.COND.value)]),
                'tributos': tributos,
                'pagos': payments,
                'numPagoElectronico': None,
            }

        return o


    def add_line(self, value, desc, localcode, quantity=1, unit=DTEValue.UNIT_DEFAULT, goods=False, service=False, tax=None):
        i = len(self.lines) + 1
        o = DTELine(i, value, desc, localcode, quantity=quantity, unit=unit, goods=goods, service=service, tax=tax)
        self.lines.append(o)


    def add_payment(self, typ, value):
        o = DTEPayment(typ, value)
        self.pay.append(o)


    def __str__(self):
        s = ''
        for k in self.k:
            s += "CAT-{:03d} {}: {}\n".format(k, fieldinfo[k], self.v[k])
        return s
