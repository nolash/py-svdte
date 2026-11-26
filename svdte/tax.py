from svdte.dte import DTEValue

class Tax:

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
        return self.gross


    def get_net(self):
        return self.net


    def get_tax(self):
        return self.tax


    def apply(self, v):
        gross = round(float(v), 2)
        self.gross += gross
        taxdelta = gross * (self.pct / 100)
        taxdelta = round(float(taxdelta), 2)
        self.tax += taxdelta
        net = self.gross - self.tax
        self.net += net
        return (net, taxdelta,)


    def serialize(self):
        o = {
                "codigo": self.typ.value[1],
                "descripcion": self.typ.value[2],
                "valor": self.tax,
            }
        return o
