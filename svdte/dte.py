"""!Top-level objects for creating, parsing and managing DTE assets.
"""
import json
import os
import enum
import datetime
import uuid
import logging

import num2words

from .base import Exportable, Importable, ValidationType
from .tax import Tax
from .running import RunningTotal
from .entity import TaxEntity, InformalEntity, entity_deserialize, self_deserialize
from .registry import fieldcount, fields, fieldinfo, DTECat, DTEValue, DTETypeReverse, DTEValueReverse, version_for, is_fiscal
from .ctrl import from_ctrl_str, ctrl_key_for
from .sign import parse_sig
from .submit import parse_seal
from . import version_string, tz

logg = logging.getLogger('dte')


def ctrl_from_dte(dte):
    v = dte.get_ctrl()
    year = dte.get_datetime().year
    return from_ctrl_str(v, year=year)


def ctrl_key_from_dte(dte):
    """!
    """
    v = ctrl_from_dte(dte)
    env = dte.get(DTECat.ENV)
    env = getattr(DTEValueReverse, DTECat.ENV.name + '_' + env)
    env = getattr(DTEValue, env.value)
    return ctrl_key_for(v[0], v[1], v[2], v[3], year=v[5], env=env)


class DTERole(enum.IntEnum):
    """!Helper enumeration to define context of clients handling imported DTE assets.
    """

    ## Client is neither receipient nor emitter.
    FOREIGN = 0
    ## Client is emitter.
    EMITTER = 1
    ## Client is recipient.
    RECIPIENT = 2


class DTEPayment:
    """!A payment object to include in a DTE asset.

    @param typ The form of payment, `svdte.registry.DTEValue` with prefix `svdte.dte.DTECat.PAY`.
    @param value The float value of a payment.
    @see `DTE`
    """
    def __init__(self, typ, value):
        self.typ = typ
        self.value = float(value)
        self.value = round(self.value, 2)


    def serialize(self):
        """!Create a dict object mapped to the payment part of the DTE JSON.

        @return Serialized payment as dict.
        @see `svdte.base.Exportable`
        @note Called as part of `DTE.serialize` `svdte.base.Exportable.export`. For DTE serialization or JSON export it is not necessary to call this directly.
        """
        o = {
                "codigo": self.typ.value[1],
                "montoPago": round(self.value, 2),
                "plazo": None,
                "referencia": "",
                "periodo": None,
                }
        return o


    @staticmethod
    def deserialize(o):
        """!Instantiate a payment object from a DTE JSON dict.

        Expects the graph under the `.resumen.pagos` key.

        @param o DTE JSON dict.
        @return Instantiated `DTEPayment` object.
        """
        k = getattr(DTEValueReverse, DTECat.PAY.name + '_' + o['codigo'])
        typ = getattr(DTEValue, k.value)
        return DTEPayment(typ, float(o['montoPago']))



class DTELine:
    """!A single invoice line item.

    If both `goods` and `services` are set to true, the @ref svdte::dte::registry::DTEValue "svdte.dte.DTEValue.PROD_BOTH" with be used as product type.

    The numeric index must be serial and unique within every single DTE"

    If fiscal is set to True, the VAT will be recorded as a tax credit (e.g. DTE asset `CCFE`). Otherwise, the VAT tax will be an opaque part of the total (e.g. DTE asset `FE`).

    @param unitprice The price of the unit defined in the line item, as float. 
    @param localcode The code the *emitter* uses to reference the product.
    @param desc Textual description of the line item.
    @param quantity The quantity of units in the line item. Defaults to 1.0.
    @param unit The type of unit in the line item; a \ref svdte::dte::registry::DTEValue "svdte.dte.DTEValue" of type \ref svdte::dte::registry::DTECat "svdte.dte.DTECat.UNIT"
    @param goods If True, the type of line item product is considered as "goods."
    @param service If True, the type of line item product is considered as "services."
    @param num The sequential number of the line in the containing `DTE`.
    @param uu Local identifier for the payment line.
    @param deduct If False, the value calculated for the line will be considered *net*, and taxes *added* from it. Default is True, for which value is considered *gross*, and tax will be *deducted*.
    @param typ Document type of containing `DTE`; a `svdte.registry.DTEValue` with prefix `svdte.registry.DTECat.DOC`.
    @see `svdte.dte.DTE.add_line`
    @see `svdte.running.RunningTotal.apply`
    """
    def __init__(self, unitprice, localcode, desc, quantity=1.0, unit=DTEValue.UNIT_DEFAULT, goods=False, service=False, num=None, uu=None, deduct=True, typ=None):
        self.code = localcode
        if uu == None:
            uu = uuid.uuid4()
        self.uu = uu
        self.num = num
        if self.num != None:
            self.num = int(num)
        self.desc = desc
        self.unit = unit
        self.qty = float(quantity)
        self.cost = float(unitprice)
        self.taxes = []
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
        self.dt = None
        self.deduct = deduct
        self.fiscal = True
        if typ in [DTEValue.DOC_FE]:
            self.fiscal = False



    def get_total(self):
        """!Return the total net amount for this line.

        @return total as float.
        """
        return self.total


    def get_description(self):
        """!Return the textual description of this line.

        @return description string.
        """
        return self.desc


    def add_tax(self, tax):
        """!Associate a tax object with this line.

        @param tax `svdte.tax.Tax` object to associate.
        """
        if tax not in self.taxes:
            self.taxes.append(tax)


    def get_taxes(self):
        """!Return the list of tax objects associated with this line.

        @return list of zero or more `svdte.tax.Tax`.
        """
        return self.taxes


    def set_sequence(self, v):
        """!Set the numeric sequence number of the line.

        Overwrites `num` set in constructor.

        @param v sequence number
        """
        #if self.num != None:
        #     AttributeError('sequence already set')
        self.num = int(v)


    def serialize(self):
        """!Create a dict object mapped to the payment part of the json-schema of the DTE.

        @return Serialized payment as dict.
        @note Called as part of `svdte.dte.DTE.serialize` and `svdte.base.Exporter.export`. For DTE serialization or JSON export it is not necessary to call this directly.
        """
        unitprice = round(self.cost, 2)
        unitprice_net = unitprice
        unitprice_gross = unitprice
        # Death and taxes
        net = self.total
        o = {
                'tributos': [],
                }
        fiscal = is_fiscal(self.typ)
        for v in self.taxes:
            #self.taxes.append(v.typ.value[1])
            #o['tributos'].append(v.serialize())
            if fiscal:
                o['tributos'].append(v.typ.value[1])
            if self.deduct:
                tax = v.tax_from(self.total)
            else:
                tax = v.tax_on(self.total)
            logg.debug('vatyp {} fiscal {} deduct {}'.format(v.typ, self.fiscal, self.deduct))
            if v.typ == DTEValue.TAX_VAT and not self.fiscal:
                o['ivaItem'] = tax
            if fiscal:
                if self.deduct:
                    unitprice_net -= v.tax_from(unitprice)
                    net -= tax
                unitprice_gross += tax

        o = o | {
            'numItem': self.num,
            'tipoItem': int(self.typ.value[1]),
            'descripcion': self.desc,
            'numeroDocumento': None,
            'codigo': self.code,
            'cantidad': self.qty,
            'uniMedida': int(self.unit.value[1]),
            'precioUni': round(unitprice_net, 2),
            'ventaGravada': round(net, 2),
            'ventaExenta': 0.0,
            'montoDescu': 0.0,
            'ventaNoSuj': 0.0,
            'codTributo': None,
            'psv': 0,
            'noGravado': 0.0,
            }

      
        # tributos cannot be empty, has to be null if no taxes
        if len(o['tributos']) == 0:
            o['tributos'] = None

        return o


    # TODO: from the line itself, there is no way to determine whether it is a fiscal object or not
    @staticmethod
    def deserialize(o, typ=None, taxes=None):
        """!Instantiate `DTELine` object from DTE JSON dict.

        @param o DTE JSON dict.
        @param typ Document type to use for `DTELine`, specified as `svdte.registry.DTEValue` of type `svdte.registry.DTECat`.
        @param taxes Taxes to apply for the `DTELine`.
        @note There is no tax detail in the jsons to correlate, so custom values would not work in deserialization.
        @note From the DTE JSON line data itself, there is no way to determine whether it is a fiscal object or not. Therefore, additional parameters are required.
        @return Instantiated `DTELine`.
        """
        k = getattr(DTEValueReverse, DTECat.UNIT.name + '_' + str(o['uniMedida']))
        unit = getattr(DTEValue, k.value)

        service = False
        goods = False
        k = getattr(DTEValueReverse, DTECat.PROD.name + '_' + str(o['tipoItem']))
        v = getattr(DTEValue, k.value)
        if v == DTEValue.PROD_BOTH:
            goods = True
            service = True
        elif v == DTEValue.PROD_SERVICE:
            service = True
        elif v == DTEValue.PROD_GOODS:
            goods = True


        deduct = not is_fiscal(typ)
        r = DTELine(
                o['precioUni'],
                o['codigo'],
                o['descripcion'],
                quantity=o['cantidad'],
                unit=unit,
                goods=goods,
                service=service,
                num=o['numItem'],
                deduct=deduct,
                typ=typ,
                )
       
        tributos = o['tributos']
        if tributos != None:
            for v in tributos:
                k = getattr(DTEValueReverse, DTECat.TAX.name + '_' + v)
                s = getattr(DTEValue, k.value)
                tax = taxes.get_typ(s)
                r.add_tax(Tax(tax))
        else:
            r.add_tax(Tax(DTEValue.TAX_VAT))

        return r


    def __str__(self):
        return '{}: {} ({} x {} @ {} = {})'.format(
                self.num,
                self.desc,
                self.qty,
                self.unit.value[2],
                self.cost,
                self.total,
                )


class DTE(RunningTotal, Exportable, Importable):
    """!A representation of a DTE asset.

    This is the primary interface for producing DTE assets.

    The object knows how to export itself to JSON, and contains methods to set all necessary fields. See :py:class:`svdte.base.Exportable` for details on the export method.

    Not all types of DTE have a *recipient*. For those who do, the parameter is mandatory.

    When used as an iterator, each `DTELine` added to the `DTE` will be returned.

    @param typ The type of DTE to generate, as \ref svdte::dte::registry::DTEValue "svdte.dte.DTEValue" of type \ref svdte::dte::registry::DTECat "svdte.dte.DTECat.DOC"
    @param emitter The *emitter* entity of the DTE, instance of \ref svdte::entity::SelfEntity.
    @param recipient The *recipient* entity of the DTE, instance of \ref svdte::entity::InformalEntity or \ref svdte::entity::TaxEntity.
    @param uu If specified, "Código de Generación" will be set to this uuid string value. Otherwise, a random number will be generated.
    @param dt If specified, the specified `datetime.datetime` will be set as emitter timestamp. Otherwise, the current datetime will be used.
    @todo Implement uuid namespace.
    @todo allow uuid string or object input.
    @see svdte::base::Exportable
    @note For now only CCFE and FE type DTEs have been tested.
    """

    ## The unit of account used for the DTE object
    account_unit_default = 'USD'

    def __init__(self, typ, emitter, recipient=None, uu=None, dt=None):
        super(DTE, self).__init__()
        k = typ.value
        if uu == None:
            uu = uuid.uuid4()
        self.uu = uu
        self.typ = typ
        self.v = []
        for i in range(fieldcount):
            self.v.append(None)
        k = typ.name.replace(DTECat.DOC.name + '_', '')
        self.k = fields[k]
        doc = typ
        # sane defaults
        #self.set(typ)
        self.v[int(DTECat.DOC.value)] = doc.value[1]
        self.set(DTEValue.GEN_ELECTRONIC)
        self.set(DTEValue.ENV_TEST)
        self.set(DTEValue.MODEL_PRIMARY)
        self.set(DTEValue.TRANSMIT_NORMAL)
        self.set(DTEValue.COND_SETTLED)

        #self.v[int(DTECat.EST.value)] = DTEValue.EST_HEAD.value[1]

        self.dt = dt
        self.emit = emitter
        self.rcpt = recipient
        self.lines = []
        self.pay = []
        self.comment = None
        self.seal = None
        self.sign = None
        self.srctyp = None
        self.src = None
        self.appendix = []
        self.account_unit = self.account_unit_default

        # iterator
        self.idx = -1


    def __iter__(self):
        self.idx = 0
        return self


    def __next__(self):
        v = None
        try:
            v = self.lines[self.idx]
        except IndexError:
            self.idx = -1
            raise StopIteration()
        self.idx += 1
        return v


    def get_account_unit(self):
        """!Unit of account getter.

        @return string
        """
        return self.account_unit


    def set_sign(self, sign, must_validate=False):
        """!Set DTE asset signature.

        Sets the entire signature bundle ready for submission.
        
        @todo signature validation.
        @see `svdte.sign.Signer`
        """
        try:
            parse_sig(sign)
        except Exception as e:
            if must_validate:
                raise e
            logg.warning('signature "{}" invalid: {}'.format(sign, e))
        self.sign = sign


    def get_sign(self):
        """!Signature getter"

        Returns the entire signature bundle.

        @return string
        @see `svdte.sign.Signer`
        """
        return self.sign


    def set_seal(self, seal, must_validate=False):
        """!Set tax authority "seal," returned from successful submission.

        @todo validate value (format).
        @see `svdte.submit.Submitter`
        """
        try:
            parse_seal(seal)
        except Exception as e:
            if must_validate:
                raise e
            logg.warning('seal "{}" invalid: {}'.format(seal, e))
        self.seal = seal


    def get_seal(self):
        """Tax authority "seal" getter.

        @return string
        @see `svdte.submit.Submitter`
        """
        return self.seal


    def set_datetime(self, dt=None):
        """!Set emittance datetime for the DTE asset.

        @param dt `datetime.datetime` to set. If None, current timestamp will be used.
        """
        if dt == None:
            if self.dt != None:
                return False
            #dt = datetime.datetime.now(datetime.timezone.utc)
            dt = datetime.datetime.now(tz)
        if self.dt != None:
            raise AttributeError('date already set')
        self.dt = dt
        return True


    def get_datetime(self):
        """!Emittance datetime getter

        @return `datetime.datetime`.
        """
        return self.dt


    def get_version(self):
        """!Get schema version for the DTE asset.

        @return version integer.
        """
        return version_for(self.typ)



    def get_description(self):
        """!DTE asset description getter.

        @return string
        """
        return self.comment


    def get_emitter(self):
        """!DTE emitter getter.

        @return `svdte.dte.TaxEntity`
        """
        return self.emit

    
    def get_recipient(self):
        """!DTE recipient getter.

        @return `svdte.dte.InformalEntity` or `svdte.dte.TaxEntity`.
        """
        return self.rcpt


    def get_ctrl(self, compressed=False):
        """!Return the *Número de Control* of the DTE asset.

        @return Número de Control string
        @see `svdte.ctrl.Ctrl`
        """
        ctrl = None
        if compressed:
            ctrl = self.emit.get_ctrl(self.typ)
        else:
            ctrl = self.emit.get_ctrl_str(self.typ)
        return ctrl


    def get_uu(self):
        """!Return the *Código de Generación* of the DTE asset.

        The unique identifier of the DTE asset is set automatically on instantiation of the object.

        @return A uuid string.
        """
        s = str(self.uu)
        return s.upper()


    def get_uu_bytes(self):
        """!Return the bytes representation of the *Código de Generación* (for use in storage).

        @return UUID bytes
        """
        return self.uu.bytes


    def get_type(self):
        """!Returns the document type set in the `typ` parameter oon instantiation.

        @return DTE type as a `svdte.registry.DTEValue` of type `svdte.registry.DTECat.DOC`
        """
        return self.typ


    def get_sourcetype(self):
        """!Returns the data source used to generate this DTE asset.

        @return `svdte.schema.ValidationType`.
        @todo Need more information than just validation type.
        """
        return self.srctyp


    def get_source(self):
        return self.src


    def validate_set(self, v, replace=False):
        """!Validate whether or not a value is valid for the type of DTE asset.

        Called by `DTE.set`.

        @param v The `svdte.registry.DTEValue` to check.
        @param replace If True, ignore already set value matching the `svdte.dte.DTECat`.
        @exception PermissionError Value for the category has already been set, and replace is `False`.
        @exception ValueError Value is not valid for the DTE type.
        """
        k = int(v.value[0])
        if k not in self.k:
            raise ValueError('invalid field {} for document type, have {}'.format(k, self.k))
        if not replace:
            if self.v[k] != None:
                raise PermissionError('value exists')
        return v


    def set(self, o, replace=False):
        """!Set a value for the DTE asset.

        @param o The enumerated value to set, as `svdte.registry.DTEValue`.
        @param replace If True, replace any existing value matching the `svdte.registry.DTECat`.
        @exception PermissionError from `validate`
        @exception ValueError from `validate`
        @see `validate`
        @todo Should store DTEValue not reverse lookup string.
        """
        o = self.validate_set(o, replace=replace)
        k = o.value[0]
        v = o.value[1]
        self.v[k] = v


    def get(self, cat):
        """!Get a value for the DTE asset.

        @param cat The prefix of the enumerated value to get, as `svdte.registry.DTECat`.
        """
        return self.v[int(cat.value[0])]


    def set_comment(self, v):
        """!Set the arbitrary comment field for the DTE.

        @param v Comment text.
        @exception AttributeError When comment has already been set.
        """
        if self.comment != None:
            raise AttributeError('comment already set')
        self.comment = v

    
    @staticmethod
    def deserialize(o, validation_type=ValidationType.LATEST, src=None):
        """!Instantiate a DTE asset from a DTE JSON dict.

        This is the correct entry point to parse a DTE JSON. The method will call deserializations on several other objects, rebuilding the entire tree.

        @param o The DTE JSON dict to create instance from.
        @param validation_type Which schemas to allow for DTE JSON dict validation.
        @return Instantiated `DTE` object.
        @todo Thoroughly document exceptions and return values also for all sub-objects processed.
        @todo Avoid hacky double-scan for taxes in cuerpoDocumento, consider adding per-line capability to TaxHeap
        @see `svdte.schema.ValidationType`.
        """
        v = getattr(DTETypeReverse, o['identificacion']['tipoDte'])
        typ = getattr(DTEValue, v.value)
        logg.debug('parsed document type {} from {}'.format(typ.value,  o['identificacion']['tipoDte']))
        emitter = self_deserialize(o['emisor'])
        recipient = None
        if o['receptor'] != None:
            recipient = entity_deserialize(o['receptor'])
        uu = uuid.UUID(o['identificacion']['codigoGeneracion'])
        dt = datetime.datetime.fromisoformat('{}T{}'.format(o['identificacion']['fecEmi'], o['identificacion']['horEmi']))

        r = DTE(typ, emitter, recipient=recipient, uu=uu, dt=dt)
        r.srctyp = validation_type
        r.src = src
        
        v = getattr(DTEValueReverse, DTECat.ENV.name + '_' + o['identificacion']['ambiente'])
        r.set(getattr(DTEValue, v.value), replace=True) #getattr(DTEValue, v))

        k = DTECat.MODEL.name + '_' + str(o['identificacion']['tipoModelo'])
        v = getattr(DTEValueReverse, k)
        r.set(getattr(DTEValue, v.value), replace=True)

        k = DTECat.TRANSMIT.name + '_' + str(o['identificacion']['tipoModelo'])
        v = getattr(DTEValueReverse, k)
        r.set(getattr(DTEValue, v.value), replace=True)

        k = DTECat.COND.name + '_' + str(o['resumen']['condicionOperacion'])
        v = getattr(DTEValueReverse, k)
        r.set(getattr(DTEValue, v.value), replace=True)

        for v in o['cuerpoDocumento']:
            tributos = v['tributos']
            if tributos != None:
                for v in tributos:
                    k = getattr(DTEValueReverse, DTECat.TAX.name + '_' + v)
                    s = getattr(DTEValue, k.value)
                    tax = Tax(s)
                    r.taxes.register(tax)

        logg.debug('rtaxes {}'.format(list(r.taxes)))
        for v in o['cuerpoDocumento']:
            ln = DTELine.deserialize(v, typ, taxes=r.taxes)
            r.add_line(ln)
 
        for v in o['resumen']['pagos']:
            pay = DTEPayment.deserialize(v)
            r.add_payment(pay.typ, pay.value)

        v = o.get('firmaElectronica')
        if v != None:
            r.set_sign(v)
            v = o.get('selloRecibido')
            if v != None:
                r.set_seal(v)
        
        for v in o['apendice']:
            r.appendix.append(v)

        return r


    def serialize(self, include_certifications=False):
        """!Create a dict object mapped to the payment part of the json-schema of the DTE.

        This will call `serialize` on all serializable objects set on the DTE asset, including instances of `svdte.entity.Entity`, `svdte.tax.Tax`, `DTELine` and `DTEPayment`.

        It also applies the current `datetime.datetime` as the time and date for invoice emission, if not already explicitly set.

        @return The serialized DTE asset as dict.
        @todo Thoroughly document exceptions and return values also for all sub-objects processed.
        @todo Split up each section in discrete functions.
        """
        self.set_datetime()
        version = self.get_version()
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
        outlines = []
        for v in self.lines:
            outlines.append(v.serialize())
        o['cuerpoDocumento'] = outlines

        payments = []
        for v in self.pay:
            payments.append(v.serialize())

        z_tax = {}
        tributos = []
        fiscal = is_fiscal(self.typ)
        for k in self.taxes:
            if fiscal:
                tributos.append(k.serialize())
            logg.debug('have tax {}'.format(k))
            z_tax[k.typ] = k.get_total()

        if fiscal:
            net_value = self.get_net()
        else:
            net_value = self.get_gross()
            tributos = None

        o['resumen'] = {
                'totalGravada': net_value,
                'totalExenta': 0,
                'totalNoSuj': 0,
                'descuGravada': 0,
                'descuExenta': 0,
                'descuNoSuj': 0,
                'porcentajeDescuento': 0,
                'totalDescu': 0,
                'subTotal': net_value,
                'subTotalVentas': net_value,
                'ivaRete': 0,
                'observaciones': self.comment,
                'montoTotalOperacion': self.get_gross(),
                'totalNoGravado': 0,
                'totalPagar': self.get_gross(),
                'totalLetras': num2words.num2words(self.get_gross(), lang='es', to='currency', currency=self.account_unit).upper(),
                'saldoFavor': 0,
                'condicionOperacion': int(self.v[int(DTECat.COND.value)]),
                'tributos': tributos,
                'pagos': payments,
                'numPagoElectronico': None,
            }

        if self.typ in [DTEValue.DOC_CCFE, DTEValue.DOC_FSEE]:
            o['resumen']['ivaPerci'] = 0
        elif self.typ in [DTEValue.DOC_FE]:
            o['resumen']['totalIva'] = z_tax[DTEValue.TAX_VAT]

        o['apendice'] = None
        if len(self.appendix) > 0:
            o['apendice'] = self.appendix
        elif self.src == None:
            o['apendice'] = []
            logg.info('no previous source, adding generator appendix')
            o['apendice'].append(
                    {
                        'campo': 'generador',
                        'etiqueta': 'Aplicación del generador de DTE',
                        'valor': 'py-svdte {} (http://defalsify.org/git/py-svdte)'.format(version_string()),
                    },
            )

        if include_certifications:
            o = self.__apply_sign_and_seal(o)
        return o


    def commit(self):
        """!Commit state change for emitter serial number for the "Número de Contról."

        @see `svdte.entity.SelfEntity.next`.
        @see `svdte.ctrl.Ctrl.next`.
        """
        self.emit.next_ctrl(self.typ)


    def __apply_sign_and_seal(self, o):
        r = {}
        if self.sign != None:
            r['firmaElectronica'] = self.sign
            if self.seal != None:
                r['selloRecibido'] = self.seal
        return o | r


    def export_finalized(self):
        """!A special-case export, to include signature and seal, since these are not part of the schema (incredibly) and will sabotage validation.

        @return JSON string including signature and seal, if available.
        @see `svdte.base.Exportable.export`
        """
        return self.export(postprocess=self.__apply_sign_and_seal)


    def add_line(self, ln):
        """!Add a invoice line item to the DTE asset.

        The line item object gets assigned with the next available sequence number.

        @param ln An invoice line of type `DTELine`
        """
        i = len(self.lines) + 1
        ln.set_sequence(i)
        self.apply(ln.get_total(), taxes=ln.get_taxes(), deduct=ln.deduct)
        self.lines.append(ln)
        logg.debug('applied seq {} to line {}'.format(i, ln))


    def add_payment(self, typ, value):
        """!Add a payment to the DTE asset.

        Creates `DTEPayment` with the given values.

        Associates it with the DTE asset.

        @see `DTEPayment` for a description of the parameters.
        """
        o = DTEPayment(typ, value)
        self.pay.append(o)


    @staticmethod
    def from_signature_blob(s):
        v = parse_sig(s)
        dte = DTE.deserialize(v[1])
        dte.set_sign(s)
        return dte


    @staticmethod
    def from_signature_file(path):
        f = open(path, 'r')
        s = f.read()
        f.close()
        s = s.rstrip()
        return DTE.from_signature_blob(s)


    def __str__(self):
        s = "{} {}".format(self.typ.value[2], self.get_uu())
        return s


class DTESig:
    """!Encapsulation of the signature to be used detached from a DTE asset.

    @param uu DTE asset "Código de Generación."
    @param signature DTE asset signature.
    """
    def __init__(self, uu, sig):
        self.uu = uu
        v = parse_sig(sig)
        self.src = v[1]
        self.sig = sig


    @staticmethod
    def deserialize(s):
        """!Instantiate object from signature blob.
        
        @param o DTE JSON dict.
        @return Instantiated `DTESeal`.
        @exception KeyError if no seal is set.
        """
        v = parse_sig(s)
        o = DTE.deserialize(v[1])
        return DTESig(o.get_uu(), s)


    @staticmethod
    def imprt(path):
        f = open(path, 'r')
        s = f.read()
        f.close()
        s = s.rstrip()
        return DTESig.deserialize(s)


    def apply(self, dte):
        uu = dte.get_uu()
        if uu != self.uu:
            raise AttributeError('uuid mismatch, dte {}, sig {}'.format(uu, self.uu))
        dte.set_sign(self.sig)


class DTESeal:
    """!Encapulation of the seal to be used detached from a DTE asset.

    @param uu DTE asset "Código de Generación."
    @param seal DTE asset seal.
    """
    def __init__(self, uu, seal):
        self.uu = uu
        parse_seal(seal)
        self.seal = seal


    @staticmethod
    def deserialize(o):
        """!Instantiate object from submission reply JSON dict.
        
        @param o DTE JSON dict.
        @return Instantiated `DTESeal`.
        @exception KeyError if no seal is set.
        """
        uu = o['codigoGeneracion']
        seal = o['selloRecibido']
        return DTESeal(uu, seal)


    @staticmethod
    def imprt(path):
        """!Instantiate object from DTE JSON file path.

        @see `DTESeal.deserialize`.
        """
        f = open(path, 'r')
        o = json.load(f)
        f.close()
        return DTESeal.deserialize(o)


    def apply(self, dte):
        """!Set stored seal on DTE asset.

        @param dte DTE asset to apply seal on.
        """
        uu = dte.get_uu()
        if uu != self.uu:
            raise AttributeError('uuid mismatch, dte {}, seal {}'.format(uu, self.uu))
        dte.set_seal(self.seal)
