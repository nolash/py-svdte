"""!Running totals and tax calculations.
"""
import enum

from svdte.registry import DTEValue


def trunc_precision(v, precision=2):
    r = int(v * 10 ** precision)
    return r / 10 ** precision


class TaxBurden(enum.IntEnum):
    TAX_VAT    = 13
    TAX_TOURIST_ACCOM = 5


class Tax:
    """!Calculates tax splits for used in the resume part of the DTE asset, aswell as keeping the running total.

    @param typ Type of tax calculation to use, specified as \ref svdte::dte::registry::DTEValue "svdte.dte.DTEValue" of type \ref svdte::dte::registry::DTECat "svdte.dte.DTECat.TAX"
    @param customval: For any case where tax is not explicitly defined by the tax type, an arbitrary percentage can be given here. int `0 <= n <= 100`
    @exception ValueError Invalid custom value.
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
        return self.typ


    def get_total(self):
        """!Get tax running total.

        @return Total as float
        """
        return self.z


    def tax_from(self, v):
        """!Get tax for given value

        @return Tax split value as float
        """
        taxdelta = v - (v / self.div)
        #return trunc_precision(float(taxdelta))
        return round(float(taxdelta), 2)


    def tax_on(self, v):
        taxdelta = v * self.pct
        return round(float(taxdelta), 2)

    
    def seize_from(self, v):
        """!Apply a value to the running total and tax calculation.

        Deducts the tax from the value.

        @param v Float value to apply.
        @return The net value aswell as the tax split of the value given, respectively as `tuple(float, float)`
        """
        gross = round(float(v), 2)
        tax = self.tax_from(gross)
        self.z += tax
        return tax


    def pile_on(self, v):
        """!Apply a value to the running total and tax calculation.

        Adds the tax to the value.

        @param v Float value to apply.
        @return The net value aswell as the tax split of the value given, respectively as `tuple(float, float)`
        """
        net = round(float(v), 2)
        tax = self.tax_on(net)
        self.z += tax
        return tax


    def serialize(self):
        """!@see \ref base::Exportable.serialize
        """
        o = {
                "codigo": self.typ.value[1],
                "descripcion": self.typ.value[2],
                "valor": self.z,
            }
        return o
