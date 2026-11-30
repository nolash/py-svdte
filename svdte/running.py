"""!Running total handling for DTE assets
"""
import logging

from svdte.registry import DTEValue

logg = logging.getLogger('running')


class RunningTotal:
    """!Embedded in @ref svdte::dte::dte::DTE to track the running total of added lines.

    """
    def __init__(self):
        self.gross = 0.0
        self.net = 0.0
        self.taxes = {}


    def __register_tax(self, tax):
        if tax == None:
            return
        if self.taxes.get(tax) != None:
            return
        self.taxes[tax] = tax.typ.value[1]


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


    def apply(self, v, taxes=[]):
        """!Apply a value to the running total and tax calculation.

        The running total is split and modified according to the provided tax objects. Note that tax objects maintain their own totals.

        @param v Float value to apply.
        @param taxes Array of tax objects to apply splits for.
        @return The net value aswell as the tax split of the value given, respectively as `tuple(float, float)`
        """
        gross = round(float(v), 2)
        self.gross += gross
        z_tax = 0.0
        for o in taxes:
            self.__register_tax(o)
            r = o.seize_from(gross)
            z_tax += r
            logg.debug('apply tax {} of {} from {}'.format(o, r, gross))
        net = self.gross - z_tax
        self.net += net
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
