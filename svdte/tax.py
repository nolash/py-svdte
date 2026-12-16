"""!Tax types and calculations.

Note that this object does not include deserialization because running total will be recalculated every instance.

@todo Implement comparison with DTE JSON resumen to verify the values given.
"""
import enum
import logging

from svdte.registry import DTEValue

logg = logging.getLogger('tax')


def trunc_precision(v, precision=2):
    """!Discard decimals of lower order than the given precision (i.e. round down).
    """
    r = int(v * 10 ** precision)
    return r / 10 ** precision


class TaxBurden(enum.IntEnum):
    """!Percentage value of tax types.

    Matches tax types for `svdte.registry.DTECat.TAX`

    Integer in range 0 - 100, where 100 is 100%.
    """

    ## VAT tax type
    TAX_VAT    = 13
    ## Special tax for unregistered tourist accomodations.
    TAX_TOURIST_ACCOM = 5


class TaxHeap:
    """!A collection of taxes to be applied on an invoice line or running total.

    Each of the tax objects in the collection keeps record of their respective running totals of relveant tax splits.

    Iterable object where items returned are each individual `svdte.tax.Tax` object that applies, in no particular order.
    """
    def __init__(self):
        self.tax = {} # key to tax object
        self.tax_r = {} # tax object to key
        self.z = 0.0


    def __iter__(self):
        self.idx = 0
        self.it = list(self.tax_r.keys())
        return self


    def __next__(self):
        v = None
        try:
            v = self.it[self.idx]
        except IndexError:
            self.idx = -1
            self.it = None
            raise StopIteration()
        self.idx += 1
        return v


    def register(self, v):
        """!Add a tax object to the collection of taxes to apply.

        May be specified as an instantiated `svdte.tax.Tax` object, where the caller is responsible for its contents.

        May also be specified as a `svdte.registry.DTEValue` of type `svdte.registry.DTECat.TAX`. A new `svdte.tax.Tax` object will be instantiated matching the type.

        @param v `svdte.tax.Tax` or `svdte.registry.DTEValue`.
        @return The `svdte.tax.Tax` object added to the collection.
        """
        if v == None:
            raise ValueError('attempt register empty tax object')
        typ = None
        tax = None
        other = None
        if isinstance(v, DTEValue):
            typ = v
            tax = Tax(typ)
        elif isinstance(v, Tax):
            tax = v
            typ = tax.typ
        else:
            raise ValueError('invalid tax object')
        logg.debug('have tax {} {}'.format(tax, v))
        v = self.tax.get(typ)
        if v != None:
            return v
        self.tax[typ] = tax
        self.tax_r[tax] = typ
        return tax


    def get_typ(self, tax):
        """!Get the `svdte.registry.DTEValue` value representing the given tax object.
    
        Registers the `svdte.tax.Tax` object if it does not exist in collection. 
        
        @param tax `svdte.tax.Tax` object.
        @return Tax identifier as `svdte.registry.DTEValue` of type `svdte.registry.DTECat.TAX`.
        """
        tax = self.register(tax)
        return self.tax_r[tax]


    def get_tax(self, typ):
        """!Get the `svdte.tax.Tax` object matching the given type.

        Instantiates and registers the `svdte.tax.Tax` object if it does not exist in collection. 

        @param typ Tax identifier as `svdte.registry.DTEValue` of type `svdte.registry.DTECat.TAX`.
        @return `svdte.tax.Tax` object.
        """
        self.register(typ)
        return self.tax[typ]


    def get_total(self, typ=None):
        """!Get running total for a single tax type or across all tax types.
        
        @param typ If set, return total for only that tax type. If not, return for all.
        @return Total according to typ param.
        """
        if typ != None:
            self.register(typ)
            return self.tax[typ].get_total()

        z = 0.0
        for k in self.tax.keys():
            z += self.tax[k].get_total()
        return z


class Tax:
    """!Calculates tax splits for used in the resume part of the DTE asset, aswell as keeping the running total.

    @param typ Type of tax calculation to use, specified as `svdte.registry.DTEValue` of type `svdte.registry.DTECat.TAX`.
    @param customval: For any case where tax is not explicitly defined by the tax type, an arbitrary percentage can be given here. int `0 <= n <= 100`
    @exception ValueError Invalid custom value.
    @warning There is no guarantee that an arbitrary `customval` will be accepted during submission. Use at your own risk.
    """
    def __init__(self, typ, customval=0):
        self.typ = typ
        pct = 0
        if typ == DTEValue.TAX_VAT:
            pct = 13
        elif typ == DTEValue.TAX_TOURIST_ACCOM:
            pct = 5
        else:
            if customval < 0 or customval > 100:
                raise ValueError('invalid tax value invalid: {}'.format(customval))
            self.pct = customval
        self.z = 0.0
        self.pct = pct / 100
        self.div = 1.0 + self.pct


    def get_type(self):
        """!Get the tax type of this tax object as `svdte.registry.DTEValue` of type `svdte.registry.DTECat`.

        @return The type.
        """
        return self.typ


    def get_total(self):
        """!Get the running total of this tax.

        @return Total as float
        """
        return self.z


    def tax_from(self, v):
        """!Get tax deducted from the given value (gross).

        @return Tax split value as float.
        """
        taxdelta = v - (v / self.div)
        #return trunc_precision(float(taxdelta))
        return round(float(taxdelta), 2)


    def tax_on(self, v):
        """!Get tax added to the given value (net).

        @return Tax split value as float.
        """
        taxdelta = v * self.pct
        return round(float(taxdelta), 2)

    
    def seize_from(self, v):
        """!Apply a value to the running total and tax calculation.

        Deducts the tax from the value.

        @param v Float value to apply.
        @return The tax split of the value given.
        """
        gross = round(float(v), 2)
        tax = self.tax_from(gross)
        self.z += tax
        return tax


    def pile_on(self, v):
        """!Apply a value to the running total and tax calculation.

        Adds the tax to the value.

        @param v Float value to apply.
        @return The tax split of the value given.
        """
        net = round(float(v), 2)
        tax = self.tax_on(net)
        self.z += tax
        return tax


    def serialize(self):
        """!Create a DTE JSON dict object corresponding to an element in the `tributos` part of the `resumen` key.

        @see `base.Exportable.serialize`
        """
        o = {
                "codigo": self.typ.value[1],
                "descripcion": self.typ.value[2],
                "valor": self.z,
            }
        return o
