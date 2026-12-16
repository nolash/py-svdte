"""!Running total handling for DTE assets
"""
import logging

from svdte.registry import DTEValue
from svdte.tax import Tax, TaxHeap

logg = logging.getLogger('running')


class RunningTotal:
    """!Embedded in `svdte.dte.DTE` to track the running total of added lines.
    """
    def __init__(self):
        self.gross = 0.0
        self.net = 0.0
        self.taxes = TaxHeap()
        #self.taxes = {}
        self.tax = 0.0
        #self.tax_typ_total = {}


    def get_gross(self):
        """!Get gross running total.

        @return Total as float
        """
        return round(self.gross, 2)


    def get_net(self):
        """!Get net running total.

        @return Total as float
        """
        return round(self.net, 2)


    def get_tax(self):
        """!Get tax running total.

        @return Total as float
        """
        return self.tax


    def get_tax_typ(self, typ):
        """!Get tax object specified by given type.

        @param typ Tax type as `svdte.dte.DTEValue` of type `svdte.dte.DTECat`. 
        @return `svdte.tax.Tax` 
        """
        return self.taxes.get_tax(typ)
        

    def get_tax_for(self, typ):
        """!Get tax running total for given type.

        @param typ Tax type as `svdte.dte.DTEValue` of type `svdte.dte.DTECat`. 
        @return Total as float
        """
        o = self.taxes.get_tax(typ)
        return o.get_total()


    def apply(self, v, taxes=[], deduct=True):
        """!Apply a value to the running total and tax calculation.

        The running total is split and modified according to the provided tax objects. Note that tax objects maintain their own totals.

        @param v Float value to apply.
        @param taxes Array of tax objects to apply splits for.
        @param deduct If true, value is considered gross and tax will be deducted from it. Otherwise, it is considered net, and will be added to it.
        @return The net value aswell as the tax split of the value given, respectively as `tuple(float, float)`
        """
        gross = 0.0
        net = 0.0
        if deduct:
            gross = round(float(v), 2)
            self.gross += gross
        else:
            net = round(float(v), 2)
            self.net += net
        z_tax = 0.0
        for o in taxes:
            #typ = self.__register_tax(o)
            o = self.taxes.register(o)
            if deduct:
                r = o.seize_from(gross)
            else:
                r = o.pile_on(net)
            z_tax += r
        if deduct:
            net = gross - z_tax
            self.net += net
            #logg.debug('apply tax {} of {} from gross {}'.format(o, r, gross))
            #logg.debug('running net {} gross {}'.format(o, self.net, self.gross))
        else:
            gross = net + z_tax
            self.gross += gross
            #logg.debug('apply tax {} of {} on net {}'.format(o, r, net))
            #logg.debug('running net {} gross {}'.format(o, self.net, self.gross))
        self.tax += z_tax
        return (net, z_tax,)

