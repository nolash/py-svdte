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

class DTECtrl(enum.Enum):
    """Control identfiers for _Número de Control_.
    
    Corresponds to `svdte.dte.DTECat.EST`.

    Concerns the first character of third character group in the _Número de Control_ (The `X` in `DTE-03-X000....`).

    The enumeration keys are mapped to values from `CAT-009` in *Catálogos Facturicación Electrónica*.

    .. todo::
        Generate dynamically from the csv source file.

    """
    EST01 = 'S'
    EST02 = 'M'
    EST04 = 'B'
    EST07 = 'P'
   

class DTEPayment:
    """Instantiates a payment object to include in a DTE asset.

    :param typ: The form of payment
    :type typ: A DTEValue with prefix DTECat.PAY
    :param val: the float value of a payment.
    :type val: float

    .. seealso::
        :meth:`svdte.dte.DTE.add_payment`.

    """
    def __init__(self, typ, value):
        self.typ = typ
        self.value = float(value)
        self.value = round(self.value, 2)


    def serialize(self):
        """Create a dict object mapped to the payment part of the json-schema of the DTE.

        :return: Serialized payment.
        :rtype: dict

        .. seealso::
            py:class:`svdte.dte.Exportable`

        .. note:
            Called as part of :meth:`svdte.dte.DTE.serialize` and :meth:`svdte.dte.DTE.export`. For DTE serialization or JSON export it is not necessary to call this directly.

        """
        o = {
                "codigo": self.typ.value[1],
                "montoPago": round(self.value, 2),
                "plazo": None,
                "referencia": "",
                "periodo": None,
                }
        return o


class DTELine:
    """A single invoice line item.

    If both `goods` and `services` are set to true, the :py:enum:`svdte.dte.DTEValue.PROD_BOTH` with be used as product type.

    The numeric index must be serial and unique within every single DTE.

    If fiscal is set to True, the VAT will be recorded as a tax credit (e.g. DTE asset DTEType.CCFE). Otherwise, the VAT tax will be an opaque part of the total (e.g. DTE asset DTEType.FE).

    :param num: The numeric index of the item in the DTE.
    :type num: int
    :param unitprice: The price of the unit defined in the line item. 
    :type unitprice: float
    :param localcode: The code the *emitter* uses to reference the product.
    :type localcode: str
    :param desc: Textual description of the line item.
    :type desc: str
    :param quantity: The quantity of units in the line item. Defaults to 1.
    :type quantity: float
    :param unit: The type of unit in the line item.
    :type unit: A `svdte.DTEValue` of type DTECat.UNIT
    :param goods: Whether the type of line item product is considered as "goods."
    :type goods: boolean
    :param service: Whether the type of line item product is considered as "services."
    :type service: boolean
    :param tax: A tax object to include. Required for all invoices.
    :type tax: :py:class:`svdte.tax.Tax`
    :param fiscal: Whether or not this is a part of a fiscal invoice.
    :type fiscal: boolean

    .. seealso::
        :meth:`svdte.dte.DTE.add_line`.

    .. todo::
        Find a more elegant way to sort the "fiscal" VAT issue.

    """
    def __init__(self, num, unitprice, localcode, desc, quantity=1.0, unit=DTEValue.UNIT_DEFAULT, goods=False, service=False, tax=None, fiscal=True):
        self.code = localcode
        self.uu = uuid.uuid4()
        self.num = int(num)
        self.desc = desc
        self.unit = unit
        self.qty = float(quantity)
        self.cost = float(unitprice)
        self.fiscal = fiscal
        if tax == None:
            tax = default_tax
        self.tax = tax
        self.typ = None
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
        """Create a dict object mapped to the payment part of the json-schema of the DTE.

        :return: Serialized payment.
        :rtype: dict

        .. note:
            Called as part of :meth:`svdte.dte.DTE.serialize` and :meth:`svdte.dte.DTE.export`. For DTE serialization or JSON export it is not necessary to call this directly.

        """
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
        if not self.fiscal:
            o['ivaItem'] = self.tax.tax_for(self.total)
        return o


class DTE(Exportable):
    """A representation of a DTE asset.

    This is the primary interface for producing DTE assets.

    The object knows how to export itself to JSON, and contains methods to set all necessary fields. See :py:class:`svdte.base.Exportable` for details on the export method.

    Not all types of DTE have a *recipient*. For those who do, the parameter is mandatory.

    :param typ: The type of DTE to generate.
    :type typ: `svdte.dte.DTEValue` of type `svdte.dte.DTECat.DOC`
    :param emitter: The *emitter* entity of the DTE.
    :type emitter: :py:class:`svdte.entity.SelfEntity`.
    :param recipient: The *recipient* entity of the DTE.
    :type recipient: :py:class:`svdte.entity.Entity` or :py:class:`svdte.entity.TaxEntity`

    .. seealso::
        :py:class:`svdte.base.Exportable`

    .. todo::
        For now only CCFE type DTEs have been tested.

    """

    account_unit = 'USD'
    """str: The unit of account used for the DTE object"""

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
        self.emit = emitter
        self.rcpt = recipient
        self.lines = []
        self.pay = []


    def get_ctrl(self):
        """Return the *Número de Control* of the DTE asset.

        Sets the first character of the third group to value corresponding to the :py:enum:`svdte.dte.DTECat.EST` value set.

        :returns: Número de Control
        :rtype: str

        """
        doc = int(self.v[int(DTECat.DOC.value)])
        v = self.v[int(DTECat.EST.value)]
        est = getattr(DTECtrl, 'EST' + v).value
        return 'DTE-{:02d}-{}000P001-000000000000001'.format(doc, est)


    def get_uu(self):
        """Return the *Código de Generación* of the DTE asset.

        The unique identifier of the DTE asset is set automatically on instantiation of the object.

        :returns: A uuid string.
        :rtype: str

        .. todo::
            Make the UUID value deterministic according to a seed and the values set.

        """
        s = str(self.uu)
        return s.upper()


    def get_type(self):
        """Returns the type set in the `typ` parameter oon instantiation.

        :returns: DTE type
        :rtype: :py:enum:`py:enum:svdte.dte.DTEValue` of type :py:enum:`svdte.dte.DTECat.DOC`.

        """
        return self.typ


    def validate(self, v, replace=False):
        """Validate whether or not a value is valid for the type of DTE asset.

        Called by :meth:`set` 

        :param v: The enumerated value to check
        :type v: :py:enum:`svdte.dte.DTEValue`
        :param replace: Ignore already set value matching the :py:enum:`svdte.dte.DTECat`.
        :type replace: boolean
        :raises PermissionError: Value for the category has already been set, and replace is `False`.
        :raises ValueError: Value is not valid for the DTE type.

        """
        k = int(v.value[0])
        if k not in self.k:
            raise ValueError('invalid field {} for document type, have {}'.format(k, self.k))
        if not replace:
            if self.v[k] != None:
                raise PermissionError('value exists')
        return v


    def set(self, o, replace=False):
        """Set a value for the DTE asset.

        :param o: The enumerated value to set.
        :type o: :py:enum:`svdte.dte.DTEValue`
        :param replace: Replace any existing value matching the :py:enum:`svdte.dte.DTECat`.
        :type replace: boolean
        :raises PermissionError: from :meth:validate
        :raises ValueError: from :meth:validate

        .. seealso::
            :meth:validate

        """
        o = self.validate(o, replace=replace)
        k = o.value[0]
        v = o.value[1]
        self.v[k] = v


    def serialize(self):
        """Create a dict object mapped to the payment part of the json-schema of the DTE.

        This will call :meth:serialize on all serializable objects set on the DTE asset, including instances of `Entity`, `Tax` and `DTEPayment`.

        It also applies the current `datetime` as the time and date for invoice emission.

        :returns: The serialized DTE asset.
        :rtype: dict

        """
        self.dt = datetime.datetime.now(datetime.timezone.utc)
        version = 4
        if self.typ in [DTEType.FE, DTEType.FSEE]:
            version = 2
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
        rcpt = None
        if self.rcpt != None:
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

        if self.typ in [DTEType.CCFE, DTEType.FSEE]:
                o['resumen']['ivaPerci'] = 0

        if self.typ in [DTEType.FE]:
                o['resumen']['totalIva'] = z_tax[k].tax

        return o


    def add_line(self, value, desc, localcode, quantity=1, unit=DTEValue.UNIT_DEFAULT, goods=False, service=False, tax=None):
        """Add a invoice line item to the DTE asset.

        Creates a :py:class:`svdte.dte.DTELine` with the given values.

        Associates it with the DTE asset, and assigns it the next available sequence number.

        See :py:class:`svdte.dte.DTELine` for a description of the parameters.

        .. seealso::
            :py:class:`svdte.dte.DTELine`

        """
        i = len(self.lines) + 1
        fiscal = True
        if self.typ in [DTEType.FE]:
            fiscal = False
        o = DTELine(i, value, desc, localcode, quantity=quantity, unit=unit, goods=goods, service=service, tax=tax, fiscal=fiscal)
        self.lines.append(o)


    def add_payment(self, typ, value):
        """Add a payment to the DTE asset.

        Creates :py:class:`svdte.dte.DTEPayment` with the given values.

        Associates it with the DTE asset.

        See :py:class:`svdte.dte.DTEPayment` for a description of the parameters.

        .. seealso::
            :py:class:`svdte.dte.DTEPayment`

        """
        o = DTEPayment(typ, value)
        self.pay.append(o)


    def __str__(self):
        s = ''
        for k in self.k:
            s += "CAT-{:03d} {}: {}\n".format(k, fieldinfo[k], self.v[k])
        return s
