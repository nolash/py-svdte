"""!Running totals and tax calculations.
"""
from svdte.dte import DTEValue

class Tax:
    """!Calculates tax splits for used in the resume part of the DTE asset, aswell as keeping the running total.

    @param typ Type of tax calculation to use, specified as \ref svdte::dte::registry::DTEValue "svdte.dte.DTEValue" of type \ref svdte::dte::registry::DTECat "svdte.dte.DTECat.TAX"
    @param customval: For any case where tax is not explicitly defined by the tax type, an arbitrary percentage can be given here. int `0 <= n <= 100`
    @exception ValueError Invalid custom value.
    """
    def __init__(self, typ, customval=0):
        self.typ = typ
        self.pct = 0
        if typ == DTEValue.TAX_VAT:
            self.pct = 13
        elif typ == DTEValue.TAX_TOURIST_ACCOM:
            self.pct = 7
        else:
            if customval < 0 or customval > 100:
                raise ValueError('invalid tax value invalid: {}'.format(customval))
            self.pct = customval

        self.gross = 0.0
        self.net = 0.0
        self.tax = 0.0


    def get_gross(self):
        """!Get gross running total.

        @return Total as float
        """
        return self.gross


    def get_net(self):
        """!Get net running total.

        @return Total as float
        """
        return self.net


    def get_tax(self):
        """!Get tax running total.

        @return Total as float
        """
        return self.tax


    def tax_for(self, v):
        """!Get tax for given value

        @return Tax split value as float
        """
        taxdelta = v * (self.pct / 100)
        return round(float(taxdelta), 2)


    def apply(self, v):
        """!Apply a value to the running total and tax calculation.

        @param v Float value to apply.
        @return The net value aswell as the tax split of the value given, respectively as `tuple(float, float)`
        """
        gross = round(float(v), 2)
        self.gross += gross
        taxdelta = gross * (self.pct / 100)
        taxdelta = round(float(taxdelta), 2)
        self.tax += taxdelta
        net = self.gross - self.tax
        self.net += net
        return (net, taxdelta,)


    def serialize(self):
        """!@see \ref base::Exportable.serialize
        """
        o = {
                "codigo": self.typ.value[1],
                "descripcion": self.typ.value[2],
                "valor": self.tax,
            }
        return o
