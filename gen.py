import logging

from svdte.dte import DTE, DTEType

logging.basicConfig(level=logging.DEBUG)

o = DTE(DTEType.CCFE)
