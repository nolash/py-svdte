from svdte.dte import DTEValue

class Tax:
    """Calculates tax splits for used in the resume part of the DTE asset, aswell as keeping the running total.

    :param typ: Type of tax calculation to use.
    :type typ: :py:enum:`svdte.dte.DTEValue` of type :py:enum:`svdte.dte.DTECat.TAX`
    :param customval: For any case where tax is not explicitly defined by the tax type, an arbitrary percentage can be given here.
    :type customval: int `0 <= n <= 100`
    :raises ValueError: Invalid custom value.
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


    """Get gross running total.

    :returns: Total
    :rtype: float
    """
    def get_gross(self):
        return self.gross


    """Get net running total.

    :returns: Total
    :rtype: float
    """
    def get_net(self):
        return self.net


    """Get tax running total.

    :returns: Total
    :rtype: float
    """
    def get_tax(self):
        return self.tax


    """Apply a value to the running total and tax calculation.

    :param v: The value to apply
    :type v: float
    :return: The net value aswell as the tax split of the value given.
    :rtype: tuple(float, float)
    """
    def apply(self, v):
        gross = round(float(v), 2)
        self.gross += gross
        taxdelta = gross * (self.pct / 100)
        taxdelta = round(float(taxdelta), 2)
        self.tax += taxdelta
        net = self.gross - self.tax
        self.net += net
        return (net, taxdelta,)


    """Create a dict object mapped to the tax part of the json-schema of the DTE.

    :return: Serialized tax and running total.
    :rtype: dict

    .. seealso::
        py:class:`svdte.dte.Exportable`

    .. note:
        Called as part of :meth:`svdte.dte.DTE.serialize` and :meth:`svdte.dte.DTE.export`. For DTE serialization or JSON export it is not necessary to call this directly.
    """
    def serialize(self):
        o = {
                "codigo": self.typ.value[1],
                "descripcion": self.typ.value[2],
                "valor": self.tax,
            }
        return o
