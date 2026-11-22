import os
import enum

from .registry import fields, fieldinfo, vals, logg

DTEValue = enum.Enum('DTEValue', vals)


class DTEType(enum.Enum):
    CCFE = 'Fiscal invoice with VAT'
    FSEE = 'Fiscal invoice without VAT'
    CDE = 'Donation'
    CDR = 'Withholding'
vals = None

from .dte import DTE
