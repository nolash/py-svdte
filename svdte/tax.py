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


    def split(self, v):
        gross = round(float(v), 2)
        tax = gross * (self.pct / 100)
        tax = round(float(tax), 2)
        net = gross - tax
        return (net, tax,)
