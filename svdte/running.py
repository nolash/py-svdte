"""!Running totals
"""
import logging

from svdte.dte import DTEValue

logg = logging.getLogger('running')


class RunningTotal:
    
    def __init__(self):
        self.gross = 0.0
        self.net = 0.0
        #self.tax = 0.0
        self.taxes = {}
        self.vat = None


    def __register_tax(self, tax):
        """!Register a single tax to be calculated against each delta.
        """
        if tax == None:
            return
        if self.taxes.get(tax) == None:
            return
        self.taxes[tax] = tax.typ.value[1]
        if tax.typ == DTEValue.TAX_VAT:
            self.vat = tax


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


    def get_vat(self, typ):
        return self.vat.get_total()


    def apply(self, v, taxes=[]):
        """!Apply a value to the running total and tax calculation.

        @param v Float value to apply.
        @return The net value aswell as the tax split of the value given, respectively as `tuple(float, float)`
        """
        gross = round(float(v), 2)
        self.gross += gross
        z_tax = 0.0
        for o in taxes:
            self.__register_tax(o)
            #taxdelta = gross * (self.pct / 100)
            #taxdelta = round(float(taxdelta), 2)
            r = o.seize_from(gross)
            z_tax += r
            logg.debug('apply tax {} of {} from {}'.format(o, r, gross))
        net = self.gross - z_tax
        self.net += net
        #self.tax += z_tax
        return (net, z_tax,)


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
